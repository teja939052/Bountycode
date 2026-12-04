import unittest
from app.services.learning_studio.preview_store import PreviewStore


class StoreTests(unittest.TestCase):
    def test_owner_replay_conflict(self):
        s = PreviewStore()
        sid = s.create("a", "stack", 1)["session"]
        with self.assertRaises(KeyError):
            s.action("b", sid, "add", 42, "k")
        a = s.action("a", sid, "add", 42, "k")
        self.assertEqual(a, s.action("a", sid, "add", 42, "k"))
        with self.assertRaises(ValueError):
            s.action("a", sid, "add", 43, "k")
        b = s.action("a", sid, "add", 43, "k2")
        self.assertEqual(len(b["scene"]["items"]), 5)

    def test_failed_key_not_consumed(self):
        s = PreviewStore()
        sid = s.create("a", "stack", 1)["session"]
        with self.assertRaises(ValueError):
            s.action("a", sid, "add", 1000, "k")
        self.assertEqual(s.action("a", sid, "add", 42, "k")["scene"]["items"][-1]["value"], 42)


if __name__ == "__main__":
    unittest.main()
