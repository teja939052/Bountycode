import unittest
from random import Random
from app.services.learning_studio import patterns as p
from app.services.learning_studio.engine import initial, transition, public, task, feedback, public_task
from app.services.learning_studio.session import start, act, view


class PatternTests(unittest.TestCase):
    def test_randomized_oracles(self):
        r = Random(51)
        for _ in range(400):
            a = [r.randint(-30, 30) for _ in range(r.randint(2, 10))]
            n = len(a)
            target = r.randint(-60, 60)
            k = r.randint(1, n)
            l = r.randrange(n)
            rr = r.randrange(l, n)
            for f, arr, param in [
                ("two_sum_sorted", sorted(a), target),
                ("hash_pair", a, target),
                ("fixed_window", a, k),
                ("prefix_sum", a, [l, rr]),
                ("next_greater", a, None),
                ("kadane", a, None),
            ]:
                s = p.build(f, 0, arr, param)
                while not s["done"]:
                    s = transition(s, "step")
                result = public(s)["frame"]["result"]
                if f in ("two_sum_sorted", "hash_pair"):
                    exists = any(arr[i] + arr[j] == target for i in range(n) for j in range(i + 1, n))
                    self.assertEqual(bool(result), exists)
                    if result:
                        self.assertLess(result[0], result[1])
                        self.assertEqual(arr[result[0]] + arr[result[1]], target)
                elif f == "fixed_window":
                    self.assertEqual(result, max(sum(a[i : i + k]) for i in range(n - k + 1)))
                elif f == "prefix_sum":
                    self.assertEqual(result, sum(a[l : rr + 1]))
                elif f == "next_greater":
                    self.assertEqual(result, [next((j for j in range(i + 1, n) if a[j] > a[i]), -1) for i in range(n)])
                else:
                    self.assertEqual(result, max(sum(a[i : j]) for i in range(n) for j in range(i + 1, n + 1)))

    def test_mutation_and_undo(self):
        for f in p.PATTERNS:
            s = start(f, 42)
            before = view(s)
            s = act(s, "step")
            self.assertNotEqual(view(s)["scene"], before["scene"])
            s = act(s, "back")
            self.assertEqual(view(s)["scene"], before["scene"])
            with self.assertRaises(ValueError):
                act(s, "array", [1, True])
            with self.assertRaises(ValueError):
                act(s, "array", [1, 31])
            self.assertNotIn("frames", view(s)["scene"])
            self.assertNotIn("seed", view(s)["scene"])

    def test_edge_cases(self):
        self.assertEqual(p.trace("kadane", [-9, -2, -5], None)[-1]["result"], -2)
        self.assertEqual(p.trace("next_greater", [2, 2, 2], None)[-1]["result"], [-1, -1, -1])
        self.assertEqual(p.trace("hash_pair", [4, 4], 8)[-1]["result"], [0, 1])
        self.assertEqual(p.trace("fixed_window", [-5, -4], 2)[-1]["result"], -9)
        self.assertEqual(p.trace("prefix_sum", [5, 2], [0, 0])[-1]["result"], 5)
        with self.assertRaises(ValueError):
            transition(initial("two_sum_sorted"), "array", [2, 1])

    def test_adaptation(self):
        for f in p.PATTERNS:
            s = act(start(f, 44), "challenge")
            wrong = s["task"]["answer"] + 1
            s = act(s, "answer", wrong)
            self.assertEqual(s["phase"], "probe")
            s = act(s, "answer", s["task"]["answer"])
            self.assertEqual(s["phase"], "challenge")
            self.assertEqual(view(s)["independent_successes"], 0)
            s = act(s, "answer", s["task"]["answer"])
            self.assertEqual(view(s)["independent_successes"], 1)

    def test_generated_answers(self):
        # Check generated task grading consistency and public projection.
        for f in p.PATTERNS:
            for seed in range(100):
                for level in range(3):
                    t = task(f, seed, level)
                    self.assertNotIn("answer", public_task(t))
                    self.assertTrue(feedback(t, t["answer"])["correct"])
                    self.assertNotIn(t["answer"], t["hypotheses"].values())


if __name__ == "__main__":
    unittest.main()
