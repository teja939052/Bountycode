import unittest,random,math
from itertools import combinations
from bisect import bisect_left
from app.services.learning_studio import advanced as a
from app.services.learning_studio.engine import FAMILIES,initial,task,feedback,public,transition
from app.services.learning_studio.session import start,act,view
class Advanced(unittest.TestCase):
    def test_random_oracles(self):
        r=random.Random(88)
        for _ in range(100):
            x=[r.randint(-9,9) for i in range(5)];pos=[abs(v)+1 for v in x];p=r.randint(1,15)
            for f in a.SORT:self.assertEqual(a.trace(f,x,None)[-1]['result'],sorted(x))
            self.assertEqual(a.trace('heap',x,None)[-1]['result'],min(x))
            self.assertEqual(a.trace('lower_bound',sorted(x),p)[-1]['result'],bisect_left(sorted(x),p))
            self.assertEqual(a.trace('variable_window',pos,p)[-1]['result'],max([0]+[j-i for i in range(5) for j in range(i+1,6) if sum(pos[i:j])<=p]))
            self.assertEqual(a.trace('difference',x,[1,3,4])[-1]['result'],[v+(4 if 1<=i<=3 else 0) for i,v in enumerate(x)])
            self.assertEqual(a.trace('recursion',x,None)[-1]['result'],sum(x))
            self.assertEqual(a.trace('subsets',x,None)[-1]['result'],32)
            self.assertEqual(a.trace('lis',x,None)[-1]['result'],max(len(c) for k in range(1,6) for c in combinations(x,k) if all(u<v for u,v in zip(c,c[1:]))))
            self.assertEqual(a.trace('gcd',pos,None)[-1]['result'],math.gcd(*pos[:2]))
            self.assertEqual(a.trace('bits',x,None)[-1]['result'],abs(x[0]).bit_count())
            self.assertEqual(a.trace('loop_state',x,None)[-1]['result'],sum(x))
            self.assertEqual(a.trace('linked_reverse',x,None)[-1]['links'],[-1,0,1,2,3])
            for f in a.LANG:
                for mode in (0,1):self.assertEqual(a.trace(f,x,mode)[-1]['result'],x[1] if mode and f!='c_copy' else x[0])
    def test_graphs(self):
        for seed in range(50):
            x=[random.Random(seed+i).randint(1,9) for i in range(5)];edges=[(0,1),(0,2),(1,3),(2,3),(2,4),(3,5),(4,5)];weights=[x[i%5]+1 for i in range(7)]
            for source in range(6):
                d=[float('inf')]*6;d[source]=0
                for _ in range(5):
                    for (u,v),w in zip(edges,weights):d[v]=min(d[v],d[u]+w)
                self.assertEqual(a.trace('dijkstra',x,source)[-1]['result'],d[5] if math.isfinite(d[5]) else -1)
                self.assertEqual(a.trace('dfs',x,source)[-1]['result'],sum(math.isfinite(v) for v in d))
            self.assertEqual(a.trace('dsu',x,7)[-1]['result'],1)
            order=a.trace('topological',x,0)[-1]['visited'];self.assertTrue(all(order.index(u)<order.index(v) for u,v in edges))
    def test_every_family(self):
        for f in a.META:
            s=initial(f,7);steps=0
            while not s['done']:
                s=transition(s,'step');steps+=1;self.assertLess(steps,400)
            self.assertNotIn('frames',public(s));self.assertNotIn('seed',public(s))
            for seed in range(60):
                t=task(f,seed,seed%3);self.assertTrue(feedback(t,t['answer'])['correct']);self.assertNotIn(t['answer'],t['hypotheses'].values())
            st=act(start(f,17),'challenge');self.assertNotIn('answer',view(st)['task']);st=act(st,'answer',st['task']['answer']);self.assertEqual(st['phase'],'review')
    def test_invalid(self):
        with self.assertRaises(ValueError):transition(initial('variable_window',1),'array',[1,-1])
        with self.assertRaises(ValueError):transition(initial('subsets',1),'array',[1]*7)
        with self.assertRaises(ValueError):transition(initial('difference',1),'parameter',[1,0,2])
    def test_guided_decision(self):
        s=start('python_alias',2)
        s=act(s,'step');s=act(s,'step');d=view(s)['decision'];self.assertEqual(d['choices'],['No','Yes']);self.assertNotIn('correct',d)
        s=act(s,'predict',0);self.assertIn('Not quite',s['message']);self.assertEqual(len(s['evidence']),0)
        s=act(s,'predict',1);self.assertIn('Correct',s['message']);self.assertEqual(len(s['evidence']),0)

if __name__ == '__main__': unittest.main()
