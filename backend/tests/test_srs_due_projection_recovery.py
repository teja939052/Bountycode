"""J00 recovery: due selection is a read projection, never mastery evidence."""
import asyncio
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from app.services import spaced_repetition as srs

NOW = datetime(2026, 12, 31, 4, tzinfo=timezone.utc)


class TestDueProjection(unittest.TestCase):
    def setUp(self):
        timer = patch.object(srs, 'utcnow', return_value=NOW, create=True)
        timer.start()
        self.addCleanup(timer.stop)

    def card(self, key, due):
        return srs.deserialize_state({'problem_id': key, 'user_id': 'test-learner', 'next_review': due})

    def test_preserves_existing_timezone_and_legacy_fields(self):
        state = srs.deserialize_state({'problem_id': 'arrays:bounds', 'user_id': 'u',
            'next_review': '2026-12-31T09:30:00+05:30', 'interval_days': 3,
            'review_count': 2, 'ease_factor': 2350, 'learning_step': 3,
            'last_reviewed': '2026-12-28T09:30:00+05:30'})
        self.assertEqual(state.next_review, NOW)
        self.assertEqual(state.concept_id, 'arrays:bounds')
        self.assertEqual(state.user_id, 'u')
        self.assertEqual(state.interval, 3)
        self.assertEqual(state.repetitions, 2)
        self.assertEqual(state.ease_factor, 2.35)
        self.assertEqual(state.learning_step, 3)
        self.assertEqual(state.last_reviewed, NOW - timedelta(days=3))

    def test_future_and_unknown_not_due(self):
        future = self.card('future', NOW + timedelta(seconds=1))
        due = self.card('due', NOW)
        missing = self.card('missing', None)
        invalid = self.card('invalid', 'not a timestamp')
        self.assertEqual(srs.get_due_cards([future, missing, due, invalid]), [due])
        self.assertEqual(future.next_review, NOW + timedelta(seconds=1))
        self.assertIsNone(missing.next_review)

    def test_stable_oldest_first_limit(self):
        newer = self.card('c', NOW)
        older_b = self.card('b', NOW - timedelta(days=1))
        older_a = self.card('a', NOW - timedelta(days=1))
        self.assertEqual(srs.get_due_cards([newer, older_b, older_a], 2), [older_a, older_b])

    def test_legacy_naive_datetime_is_utc(self):
        card = self.card('legacy', NOW.replace(tzinfo=None))
        self.assertEqual(card.next_review, NOW)
        self.assertEqual(srs.get_due_cards([card]), [card])

    def test_existing_async_callers_work(self):
        card = self.card('due', NOW)
        async def select():
            return await srs.get_due_cards([card])
        self.assertEqual(asyncio.run(select()), [card])

    def test_dictionary_projections_are_preserved(self):
        due = {'problem_id': 'due', 'next_review': '2026-12-31T04:00:00Z'}
        future = {'problem_id': 'future', 'next_review': '2027-01-01T00:00:00Z'}
        self.assertEqual(srs.get_due_cards([future, due]), [due])

    def test_no_result_for_zero_limit(self):
        self.assertEqual(srs.get_due_cards([self.card('due', NOW)], 0), [])
        for bad in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                srs.get_due_cards([], bad)

    def test_current_sm2_transition_unchanged(self):
        # Restore the read projection without changing existing persisted policy.
        engine = srs.SpacedRepetitionEngine()
        state = engine.create_new_card('test', 'u')
        self.assertEqual(state.next_review, NOW)
        engine.review(state, srs.ReviewGrade.GOOD)
        self.assertEqual(state.next_review, NOW + timedelta(days=1))
        self.assertEqual(state.repetitions, 1)


if __name__ == '__main__':
    unittest.main()
