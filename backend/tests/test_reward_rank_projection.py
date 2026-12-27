from app.routes.gamification import rank_projection
from app.services.gamification_core import VOYAGE_RANKS

def test_rank_projection_reuses_canonical_ladder():
    for rank in VOYAGE_RANKS:
        current = rank_projection(rank['min_level'])
        assert current['rank'] == rank['rank']
        assert current['rank_tier'] == rank['tier']
        if rank['tier'] < len(VOYAGE_RANKS) - 1:
            following = VOYAGE_RANKS[rank['tier'] + 1]
            assert current['next_rank'] == following['rank']
            assert current['next_rank_level'] == following['min_level']
        else:
            assert current['next_rank'] is None and current['next_rank_level'] is None
