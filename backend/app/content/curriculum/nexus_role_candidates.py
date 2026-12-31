"""Unpublished TW5-04 J1 candidates. Coordinator controls route registration."""
from .nexus_os import SCHEDULING, PAGE_CACHE
from .nexus_networking import CACHE_ISOLATION
from .nexus_engineering import RESOURCE_ORDER, POLICY_REFACTOR
from .nexus_interviews import PROJECT_CROSS_QUESTION, LIVE_DEBUG

from .nexus_extensions import SUPPLEMENTAL

NEXUS_ROLE_CANDIDATES = {item["slug"]: item for item in (
    SCHEDULING, PAGE_CACHE, CACHE_ISOLATION, RESOURCE_ORDER,
    POLICY_REFACTOR, PROJECT_CROSS_QUESTION, LIVE_DEBUG, *SUPPLEMENTAL,
)}
