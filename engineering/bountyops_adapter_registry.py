"""Trusted behavioral adapter registry and deterministic capability selection.

Batch 020 describes which controller-owned adapters exist and whether trusted
runtime capabilities satisfy their declared requirements. Registration and
host capability never enable a catalog check: catalog policy remains the
independent enable/disable authority. No command, executable path, repository
metadata, or candidate-controlled value is accepted by this layer.
"""
from dataclasses import dataclass
import re

from bountyops_authority import canonical
from bountyops_check_catalog import TrustedCheckCatalog, digest

SCHEMA = 1
REGISTRY_VERSION = "trusted-adapter-registry-v1"
NAME = re.compile(r"^[a-z][a-z0-9-]{1,63}$")
CAP = re.compile(r"^[a-z][a-z0-9_.-]{1,63}$")


@dataclass(frozen=True)
class AdapterDefinition:
    adapter: str
    version: str
    check_id: str
    capabilities: tuple
    plan_kind: str

    def __post_init__(self):
        if (type(self.adapter) is not str or not NAME.fullmatch(self.adapter)
                or type(self.version) is not str or not re.fullmatch(r"[1-9][0-9]{0,7}", self.version)
                or type(self.check_id) is not str
                or type(self.capabilities) is not tuple
                or any(type(x) is not str or not CAP.fullmatch(x) for x in self.capabilities)
                or tuple(sorted(set(self.capabilities))) != self.capabilities
                or type(self.plan_kind) is not str or not NAME.fullmatch(self.plan_kind)):
            raise ValueError("Invalid trusted adapter definition")


@dataclass(frozen=True)
class CapabilitySnapshot:
    capabilities: tuple

    def __post_init__(self):
        if (type(self.capabilities) is not tuple
                or any(type(x) is not str or not CAP.fullmatch(x) for x in self.capabilities)
                or tuple(sorted(set(self.capabilities))) != self.capabilities):
            raise ValueError("Invalid trusted capability snapshot")

    @property
    def sha256(self):
        return digest(canonical({"schema": SCHEMA, "capabilities": list(self.capabilities)}))


@dataclass(frozen=True)
class AdapterSelection:
    check_id: str
    adapter: str
    adapter_version: str
    plan_kind: str
    status: str
    reason: str
    capability_sha256: str
    registry_sha256: str
    catalog_sha256: str


_DEFAULT_ADAPTERS = (
    AdapterDefinition("isolated-python-tests", "1", "behavior.python.tests",
                      ("sandbox.python",), "python-plan"),
    AdapterDefinition("isolated-web-tests", "1", "behavior.web.tests",
                      ("browser.isolated", "network.loopback-only"), "web-plan"),
)


class TrustedAdapterRegistry:
    """Controller-owned adapter inventory; performs no candidate execution."""
    def __init__(self, catalog=None, adapters=_DEFAULT_ADAPTERS):
        self.catalog = TrustedCheckCatalog() if catalog is None else catalog
        if type(self.catalog) is not TrustedCheckCatalog:
            raise ValueError("Trusted catalog required")
        items = tuple(adapters)
        if not items or any(type(x) is not AdapterDefinition for x in items):
            raise ValueError("Trusted adapter definitions required")
        names = [x.adapter for x in items]
        checks = [x.check_id for x in items]
        if len(names) != len(set(names)) or len(checks) != len(set(checks)):
            raise ValueError("Duplicate trusted adapter or check binding")
        for item in items:
            definition = self.catalog.definition(item.check_id)
            if definition.scope != "behavioral" or definition.adapter != item.adapter:
                raise ValueError("Adapter does not match trusted catalog")
        self._items = {x.check_id: x for x in items}
        self._document = {
            "schema": SCHEMA, "version": REGISTRY_VERSION,
            "catalog_sha256": self.catalog.sha256,
            "adapters": [{"adapter": x.adapter, "version": x.version,
                          "check_id": x.check_id, "capabilities": list(x.capabilities),
                          "plan_kind": x.plan_kind}
                         for x in sorted(items, key=lambda y: y.check_id)],
            "candidate_commands": False, "release_authority": False,
        }
        self.sha256 = digest(canonical(self._document))

    @property
    def check_ids(self):
        return tuple(sorted(self._items))

    def definition(self, check_id):
        try:
            return self._items[check_id]
        except (KeyError, TypeError):
            raise ValueError("Unregistered trusted behavioral adapter") from None

    def select(self, check_id, capabilities):
        if type(capabilities) is not CapabilitySnapshot:
            raise ValueError("Trusted capability snapshot required")
        item = self.definition(check_id)
        policy = self.catalog.definition(check_id)
        available = set(capabilities.capabilities)
        missing = tuple(x for x in item.capabilities if x not in available)
        if not policy.enabled:
            status, reason = "BLOCKED", "catalog_adapter_disabled"
        elif missing:
            status, reason = "UNSUPPORTED", "trusted_capability_missing"
        else:
            status, reason = "SELECTED", "trusted_adapter_selected"
        return AdapterSelection(
            check_id, item.adapter, item.version, item.plan_kind, status, reason,
            capabilities.sha256, self.sha256, self.catalog.sha256,
        )

    def select_all(self, capabilities):
        return tuple(self.select(x, capabilities) for x in self.check_ids)
