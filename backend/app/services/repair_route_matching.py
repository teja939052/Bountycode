"""Distinct-family feasibility shared by repair selection and inventory audits.

Assign one unique family to each required role slot. A small augmenting-path
matching avoids enumerating every possible combination of question families.
This is structural availability, not proof of semantic independence.
"""
from collections import defaultdict


def route_possible(groups, required):
    slots = [(role, n) for role, count in required.items() for n in range(count)]
    if any(len(groups.get(role, ())) < count for role, count in required.items()):
        return False
    owners = {}

    def assign(slot, visited):
        for family in sorted(groups.get(slot[0], ())):
            if family in visited:
                continue
            visited.add(family)
            prior = owners.get(family)
            if prior is None or assign(prior, visited):
                owners[family] = slot
                return True
        return False

    return all(assign(slot, set()) for slot in slots)


def remaining_route(available, target, required, chosen_family):
    groups = defaultdict(set)
    for _, mapping in available:
        if mapping["discriminator"] == target and mapping["family"] != chosen_family:
            groups[mapping["role"]].add(mapping["family"])
    return route_possible(groups, required)
