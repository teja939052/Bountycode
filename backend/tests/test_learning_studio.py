import unittest, random
from app.services.learning_studio.engine import *
from app.services.learning_studio.session import start, act, view
from copy import deepcopy


class StudioEngineTests(unittest.TestCase):
    def test_stack_queue(self):
        for f in ('stack', 'queue'):
            s = initial(f)
            a = [x['value'] for x in s['items']]
            s = transition(s, 'add', 42)
            s = transition(s, 'remove')
            self.assertEqual(s['last'], 42 if f == 'stack' else a[0])
            self.assertEqual(len(s['items']), 3)

    def test_binary(self):
        for seed in range(40):
            for t in range(101):
                s = transition(initial('binary', seed), 'target', t)
                n = 0
                while not s['done']:
                    s = transition(s, 'step')
                    n += 1
                    self.assertLessEqual(n, 4)
                self.assertEqual(s['found'], s['items'].index(t) if t in s['items'] else None)

    def test_sort(self):
        r = random.Random(42)
        for _ in range(300):
            a = [r.randint(-10, 10) for _ in range(r.randint(2, 9))]
            s = transition(initial('insertion'), 'array', a)
            n = 0
            while not s['done']:
                s = transition(s, 'step')
                n += 1
                self.assertLess(n, 100)
            self.assertEqual(s['items'], sorted(a))
            self.assertEqual(s['swaps'], sum(x > y for i, x in enumerate(a) for y in a[i + 1:]))

    def test_bfs(self):
        for seed in range(20):
            for source in range(6):
                s = transition(initial('bfs', seed), 'source', source)
                while not s['done']:
                    s = transition(s, 'step')
                self.assertEqual(len(set(s['order'])), 6)
                self.assertEqual(s['distance'][str(source)], 0)
                for a, b in s['edges']:
                    self.assertLessEqual(abs(s['distance'][str(a)] - s['distance'][str(b)]), 1)

    def test_percentage(self):
        for seed in range(200):
            s = initial('percentage', seed)
            self.assertEqual(len(public(s)['amounts']), 1)
            s = transition(s, 'step')
            s = transition(s, 'step')
            self.assertEqual(amounts(s)[2], s['base'] * (100 + s['up']) * (100 - s['down']) // 100)

    def test_tasks(self):
        for f in FAMILIES:
            for seed in range(200):
                for level in range(3):
                    t = task(f, seed, level)
                    self.assertTrue(feedback(t, t['answer'])['correct'])
                    self.assertNotIn('answer', public_task(t))
                    self.assertNotIn('hint', public_task(t))
                    self.assertNotIn(t['answer'], t['hypotheses'].values())

    def test_adaptive(self):
        s = act(start('percentage', 1), 'challenge')
        wrong = s['task']['hypotheses']['original_base_twice']
        s = act(s, 'answer', wrong)
        self.assertEqual(s['phase'], 'probe')
        s = act(s, 'answer', s['task']['hypotheses']['original_base_twice'])
        self.assertEqual(s['phase'], 'repair')
        s = act(s, 'answer', s['task']['answer'])
        self.assertEqual(s['phase'], 'challenge')
        self.assertEqual(view(s)['independent_successes'], 0)
        s = act(s, 'hint')
        s = act(s, 'answer', s['task']['answer'])
        self.assertEqual(view(s)['independent_successes'], 0)
        s = act(s, 'answer', s['task']['answer'])
        self.assertEqual(view(s)['independent_successes'], 1)
        self.assertEqual(s['level'], 1)

    def test_invalid_and_undo(self):
        s = start('stack', 1)
        before = deepcopy(s['scene'])
        s = act(s, 'add', 42)
        s = act(s, 'back')
        self.assertEqual(s['scene'], before)
        with self.assertRaises(ValueError):
            act(s, 'add', True)
        with self.assertRaises(ValueError):
            act(s, 'add', 1000)
        self.assertEqual(s['scene'], before)


if __name__ == '__main__':
    unittest.main()
