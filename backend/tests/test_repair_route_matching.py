from itertools import product, permutations
from app.services.repair_route_matching import route_possible


def test_matching_against_exhaustive_reference():
    families=("a","b","c","d","e")
    subsets=[{f for n,f in enumerate(families) if mask & (1<<n)} for mask in range(32)]
    roles=("diagnostic","diagnostic","intervention","retest","retest")
    need={"diagnostic":2,"intervention":1,"retest":2}
    for d,i,r in product(subsets,repeat=3):
        pools=dict(diagnostic=d,intervention=i,retest=r)
        expected=any(all(f in pools[role] for f,role in zip(order,roles)) for order in permutations(families))
        assert route_possible(pools,need)==expected
