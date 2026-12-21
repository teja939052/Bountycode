import ast,unittest
from bountyops_repair_capability import structural_variants

class T(unittest.TestCase):
 def variants(self,src,symbol='f'):return structural_variants(ast.parse(src),symbol)
 def test_unknown_symbol_empty(self):self.assertEqual(self.variants('def f(x): return x','g'),())
 def test_return_negation(self):self.assertIn('return-not',{x.label for x in self.variants('def f(x): return x > 0')})
 def test_return_unnot(self):self.assertIn('return-unnot',{x.label for x in self.variants('def f(x): return not x')})
 def test_sorted_candidate(self):self.assertIn('return-sorted',{x.label for x in self.variants('def f(x): return x')})
 def test_reversed_candidate(self):self.assertIn('return-reversed',{x.label for x in self.variants('def f(x): return x')})
 def test_valueerror_guard(self):self.assertIn('guard-none-valueerror',{x.label for x in self.variants('def f(x): return x')})
 def test_typeerror_guard(self):self.assertIn('guard-none-typeerror',{x.label for x in self.variants('def f(x): return x')})
 def test_guard_is_none(self):
  v=next(x for x in self.variants('def f(x): return x') if x.label=='guard-none-valueerror');src=ast.unparse(v.tree);self.assertIn('x is None',src)
 def test_guard_raises(self):
  v=next(x for x in self.variants('def f(x): return x') if x.label=='guard-none-valueerror');self.assertIn('raise ValueError()',ast.unparse(v.tree))
 def test_multiple_args_bounded(self):self.assertEqual(sum(x.label=='guard-none-valueerror' for x in self.variants('def f(a,b,c,d): return a')),3)
 def test_no_expected_output_api(self):
  import inspect,bountyops_repair_capability as m
  self.assertNotIn('expected_json',inspect.getsource(m))
 def test_no_acceptance_api(self):
  import bountyops_repair_capability as m
  self.assertFalse(any(x.startswith('verify') or x.startswith('accept') for x in dir(m)))
 def test_generated_trees_compile(self):
  for x in self.variants('def f(x):\n return x + 1\n'):compile(ast.fix_missing_locations(x.tree),'<repair>','exec')
 def test_original_tree_not_mutated(self):
  t=ast.parse('def f(x): return x');before=ast.dump(t);self.variants('def f(x): return x');self.assertEqual(ast.dump(t),before)
 def test_no_release_authority(self):
  import bountyops_repair_capability as m
  self.assertFalse(hasattr(m,'release_authorized'))
if __name__=='__main__':unittest.main()
