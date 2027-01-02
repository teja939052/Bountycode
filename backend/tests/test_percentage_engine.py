import unittest
from app.services.percentage_engine import *
class TestEngine(unittest.TestCase):
    def test_exact(self): self.assertEqual(trace(scenario())[-1],960)
    def test_scene(self):
        self.assertEqual(len(scene(scenario(),0)['nodes']),1)
        self.assertEqual(scene(scenario(),2)['edges'][1]['base'],'1200')
    def test_diagnosis(self):
        s=scenario(); self.assertEqual(diagnose(s,1000)['candidates'],['original_base']); self.assertEqual(evaluate_probe(s,1000,['original_base']),'supported_original_base')
        self.assertEqual(evaluate_probe(s,1200,['original_base']),'base_understood_check_arithmetic')
    def test_hint_context(self): self.assertIn('1200',hint(scenario(),2)); self.assertIn('600',hint(scenario(500),2))
    def test_variants(self):
        for seed in range(1000):
            s=variant(seed); self.assertTrue(diagnose(s,display(trace(s)[-1]))['correct']); self.assertNotEqual(predictions(s)['correct'],predictions(s)['original_base'])
    def test_invalid(self):
        for x in ['NaN','Infinity',True,-1]:
            with self.assertRaises(ValueError): scenario(x)
    def test_equal_bases_do_not_imply_which_base_was_used(self):
        s = scenario(100, 0, 20)
        question = probe(s)
        self.assertEqual(question['options'], ['100'])
        self.assertIn('cannot distinguish', question['prompt'])
        self.assertEqual(evaluate_probe(s, 100, ['original_base']), 'uncertain')
        self.assertEqual(evaluate_probe(s, 100, ['unclassified']), 'uncertain')
        self.assertIn('original and current bases are equal', hint(s, 2))
        self.assertNotIn('not 100', hint(s, 2))

    def test_no_forced_diagnosis(self): self.assertEqual(diagnose(scenario(),42)['candidates'],['unclassified'])
if __name__=='__main__': unittest.main()
