import unittest
from dataclasses import replace

from bountyops_adapter_registry import (AdapterDefinition, CapabilitySnapshot,
                                        TrustedAdapterRegistry)
from bountyops_check_catalog import CheckDefinition, TrustedCheckCatalog


def catalog(*, python_enabled=False, web_enabled=False):
    return TrustedCheckCatalog((
        CheckDefinition("static.python.ast", "1", "python-ast", "static"),
        CheckDefinition("behavior.python.tests", "1", "isolated-python-tests", "behavioral", python_enabled),
        CheckDefinition("behavior.web.tests", "1", "isolated-web-tests", "behavioral", web_enabled),
    ))


class AdapterRegistryTests(unittest.TestCase):
    def test_default_catalog_policy_blocks_even_when_capability_exists(self):
        r=TrustedAdapterRegistry(); s=r.select("behavior.python.tests",CapabilitySnapshot(("sandbox.python",)))
        self.assertEqual(("BLOCKED","catalog_adapter_disabled"),(s.status,s.reason))

    def test_enabled_python_adapter_is_selected_with_exact_capability(self):
        r=TrustedAdapterRegistry(catalog(python_enabled=True)); s=r.select("behavior.python.tests",CapabilitySnapshot(("sandbox.python",)))
        self.assertEqual("SELECTED",s.status); self.assertEqual("python-plan",s.plan_kind)

    def test_enabled_adapter_without_capability_is_unsupported(self):
        r=TrustedAdapterRegistry(catalog(python_enabled=True)); s=r.select("behavior.python.tests",CapabilitySnapshot(()))
        self.assertEqual(("UNSUPPORTED","trusted_capability_missing"),(s.status,s.reason))

    def test_web_requires_all_controller_capabilities(self):
        r=TrustedAdapterRegistry(catalog(web_enabled=True))
        self.assertEqual("UNSUPPORTED",r.select("behavior.web.tests",CapabilitySnapshot(("browser.isolated",))).status)
        self.assertEqual("SELECTED",r.select("behavior.web.tests",CapabilitySnapshot(("browser.isolated","network.loopback-only"))).status)

    def test_selection_is_deterministic_and_digest_bound(self):
        r=TrustedAdapterRegistry(catalog(python_enabled=True)); c=CapabilitySnapshot(("sandbox.python",)); a=r.select("behavior.python.tests",c); b=r.select("behavior.python.tests",c)
        self.assertEqual(a,b); self.assertEqual(r.sha256,a.registry_sha256); self.assertEqual(c.sha256,a.capability_sha256)

    def test_select_all_uses_sorted_registry_inventory(self):
        r=TrustedAdapterRegistry(catalog()); out=r.select_all(CapabilitySnapshot(()))
        self.assertEqual(tuple(sorted(x.check_id for x in out)),tuple(x.check_id for x in out))

    def test_unknown_or_static_check_cannot_be_selected(self):
        r=TrustedAdapterRegistry(catalog())
        with self.assertRaises(ValueError): r.select("static.python.ast",CapabilitySnapshot(()))
        with self.assertRaises(ValueError): r.select("behavior.unknown",CapabilitySnapshot(()))

    def test_registry_rejects_adapter_catalog_mismatch(self):
        c=catalog(); bad=AdapterDefinition("other-adapter","1","behavior.python.tests",(),"python-plan")
        with self.assertRaises(ValueError): TrustedAdapterRegistry(c,(bad,))

    def test_registry_rejects_duplicate_check_binding(self):
        c=catalog(); a=AdapterDefinition("isolated-python-tests","1","behavior.python.tests",("sandbox.python",),"python-plan"); b=AdapterDefinition("other-adapter","1","behavior.python.tests",(),"python-plan")
        with self.assertRaises(ValueError): TrustedAdapterRegistry(c,(a,b))

    def test_capability_snapshot_rejects_duplicates_and_untrusted_shape(self):
        with self.assertRaises(ValueError): CapabilitySnapshot(("sandbox.python","sandbox.python"))
        with self.assertRaises(ValueError): CapabilitySnapshot(("Bad Capability",))
        with self.assertRaises(ValueError): TrustedAdapterRegistry(catalog()).select("behavior.python.tests",("sandbox.python",))

    def test_definition_requires_canonical_sorted_capabilities(self):
        with self.assertRaises(ValueError): AdapterDefinition("isolated-web-tests","1","behavior.web.tests",("network.loopback-only","browser.isolated"),"web-plan")

    def test_candidate_controlled_command_fields_do_not_exist(self):
        fields=AdapterDefinition.__dataclass_fields__; selection=__import__('bountyops_adapter_registry').AdapterSelection.__dataclass_fields__
        for name in ("command","argv","cwd","executable","script","expected"):
            self.assertNotIn(name,fields); self.assertNotIn(name,selection)

    def test_capability_does_not_override_disabled_catalog(self):
        r=TrustedAdapterRegistry(catalog()); c=CapabilitySnapshot(("browser.isolated","network.loopback-only","sandbox.python"))
        self.assertTrue(all(x.status=="BLOCKED" for x in r.select_all(c)))

    def test_registry_digest_changes_with_trusted_adapter_version(self):
        c=catalog(python_enabled=True); a=AdapterDefinition("isolated-python-tests","1","behavior.python.tests",("sandbox.python",),"python-plan"); b=replace(a,version="2")
        self.assertNotEqual(TrustedAdapterRegistry(c,(a,)).sha256,TrustedAdapterRegistry(c,(b,)).sha256)

    def test_release_authority_is_absent_from_selection(self):
        s=TrustedAdapterRegistry(catalog(python_enabled=True)).select("behavior.python.tests",CapabilitySnapshot(("sandbox.python",)))
        self.assertNotIn("release_authorized",s.__dataclass_fields__)

if __name__=="__main__": unittest.main()
