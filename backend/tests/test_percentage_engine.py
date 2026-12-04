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
    def test_no_forced_diagnosis(self): self.assertEqual(diagnose(scenario(),42)['candidates'],['unclassified'])
if __name__=='__main__': unittest.main()
