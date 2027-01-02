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


def test_percentage_extremes_and_changing_base_invariants():
    from fractions import Fraction

    for base in ("1", "80.25", "100", "1000000"):
        for increase in (0, 20, 100):
            for decrease in (0, 20, 100):
                case = scenario(base, increase, decrease)
                values = trace(case)
                original = Fraction(base)
                assert values[0] == original
                assert values[1] - original == original * Fraction(increase, 100)
                assert values[1] - values[2] == values[1] * Fraction(decrease, 100)
                assert Fraction(0) <= values[2] <= values[1]
                view = scene(case, 2)
                assert Fraction(view["edges"][1]["base"]) == values[1]
                assert Fraction(view["edges"][1]["delta"]) == values[2] - values[1]
                assert diagnose(case, display(values[-1]))["correct"] is True
                if increase == 0:
                    assert evaluate_probe(case, display(original), ["original_base"]) == "uncertain"


def test_equal_up_then_down_shortcut_agrees_with_exact_trace():
    from fractions import Fraction

    for base in (80, 100, 1000):
        for rate in (0, 1, 10, 20, 50, 100):
            case = scenario(base, rate, rate)
            final = trace(case)[-1]
            net_decrease_percent = (Fraction(base) - final) * 100 / base
            assert net_decrease_percent == Fraction(rate * rate, 100)


def test_full_decrease_loses_original_amount_information():
    finals = [trace(scenario(base, 20, 100))[-1] for base in (50, 100, 500)]
    assert finals == [0, 0, 0]


def test_registered_percentage_engine_keeps_equal_base_probe_uncertain():
    from app.services.lesson_runtime import PercentageLaboratoryEngine

    engine = PercentageLaboratoryEngine()
    state = engine.initialize({"base": 100, "up": 0, "down": 20}, seed=1)
    state = engine.transition(state, "predict", {"answer": "100"})
    state = engine.transition(state, "next_step", {})
    state = engine.transition(state, "next_step", {})
    assert "probe" in engine.allowed_actions(state)
    state = engine.transition(state, "probe", {"probe_answer": "100"})
    assert engine.public_view(state)["probe_finding"] == "uncertain"
    assert engine.public_view(state)["retest_passed"] is False
