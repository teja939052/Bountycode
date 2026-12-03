import json,sys,unittest,os,sqlite3,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
# Pass the integrated repository backend directory or the previous A–Z package backend.
BACKEND=os.environ.get('BOUNTYCODE_BACKEND')
if not BACKEND: raise RuntimeError('Set BOUNTYCODE_BACKEND to the existing backend directory')
sys.path.insert(0,BACKEND)
from app.services import program_machine as pm, domain_laboratories as labs
P=json.loads((ROOT/'content_intake/lesson_packages.json').read_text())
K=json.loads((ROOT/'content_intake/private_assessments.json').read_text())
KEYS={k['assessment_ref']:k for k in K}; PACK={p['lesson_id'].split('.')[-1]:p for p in P}
def key(slug,suffix):return KEYS[f'bc.exp.v1.{slug}.{suffix}.key']
def answer(slug,suffix):
    k=key(slug,suffix)
    if 'expected_integer' in k:return k['expected_integer']
    a=next(a for a in PACK[slug]['activities'] if a.get('assessment_ref')==k['assessment_ref'])
    return next(o['text'] for o in a['parameters']['question']['options'] if o['id'] in k['correct_option_ids'])
class Content(unittest.TestCase):
    def test_unique(self):
        self.assertEqual(len(P),len({p['lesson_id'] for p in P}));self.assertEqual(len(K),len(KEYS))
        acts=[a['id'] for p in P for a in p['activities']];self.assertEqual(len(acts),len(set(acts)))
    def test_draft_only(self):
        for p in P:
            self.assertEqual(p['personalization_metadata']['trust'],'UNVERIFIED');self.assertEqual(p['personalization_metadata']['publication'],'UNPUBLISHED')
        for k in K:self.assertEqual((k['trust'],k['publication']),('UNVERIFIED','UNPUBLISHED'))
    def test_private_boundary(self):
        banned={'correct_option_ids','expected_integer','correct_index','answer','expected_answer','solution','explanation','deterministic_answer_key'}
        def walk(x):
            if isinstance(x,dict):
                self.assertFalse(banned&x.keys());[walk(v) for v in x.values()]
            elif isinstance(x,list):[walk(v) for v in x]
        walk(P)
    def test_assessment_links(self):
        refs=[]
        for p in P:
            for a in p['activities']:
                if not a['scored']:self.assertNotIn('assessment_ref',a);continue
                ref=a['assessment_ref'];refs.append(ref);k=KEYS[ref];q=a['parameters']['question'];self.assertEqual(k['skill_id'],p['skill_id']);self.assertEqual(k['lesson_id'],p['lesson_id']);self.assertTrue(q['prompt']);self.assertEqual(len(k['hints']),2);self.assertTrue(all(k['hints']));self.assertNotEqual(*k['hints']);self.assertTrue(k['explanation'])
                if q['format']=='single':
                    self.assertEqual(len(q['options']),4);self.assertEqual(len({o['text'] for o in q['options']}),4);self.assertEqual(len(k['correct_option_ids']),1);self.assertIn(k['correct_option_ids'][0],{o['id'] for o in q['options']})
                else:self.assertEqual(q['format'],'numeric');self.assertIs(type(k['expected_integer']),int)
        self.assertEqual(sorted(refs),sorted(KEYS))
    def test_lesson_sequence(self):
        for p in P:
            a=p['activities'];self.assertEqual(a[0]['intent'],'predict');self.assertEqual(a[-1]['intent'],'transfer');self.assertEqual(sum(x['scored'] for x in a),3);self.assertTrue(any(x['parameters'].get('block',{}).get('paragraphs') for x in a))
    def test_context(self):
        for slug in ['cpp-reference','python-alias','java-dispatch','pseudocode-accumulator','sql-left-join','os-round-robin','reasoning-order','verbal-evidence','interview-complexity']:
            self.assertTrue(PACK[slug]['activities'][0]['parameters']['question'].get('context'))
    def test_program_loop(self):
        for limit,inclusive,suffix in [(5,True,'predict'),(5,False,'practice'),(0,True,'transfer')]:
            v=pm.public_view(pm.run(pm.initialize(pm.loop_program(limit,inclusive))))
            self.assertEqual(v['status'],'halted');self.assertEqual(v['output'],[answer('pseudocode-accumulator',suffix)])
    def test_binary_search(self):
        a=[2,5,8,12,16,23];v=pm.public_view(pm.run(pm.initialize(pm.binary_search_program(),{'a':a,'target':16})))
        self.assertEqual(v['output'],[4]);self.assertEqual(answer('binary-search','predict'),3)
    def test_bfs(self):
        f=labs.bfs_frames({'A':['B','C'],'B':['D'],'C':['D','E'],'D':[],'E':[]},'A')[-1];self.assertEqual(f['distance']['E'],answer('bfs-queue','predict'));self.assertEqual(len(f['visited']),len(set(f['visited'])))
    def test_join_against_sqlite(self):
        con=sqlite3.connect(':memory:');con.executescript('CREATE TABLE e(name,dept_id);CREATE TABLE d(id,label);INSERT INTO e VALUES ("Ana",1),("Ben",2),("Cy",NULL);INSERT INTO d VALUES (1,"Ops"),(1,"Support"),(NULL,"Unknown");')
        for kind,suffix in [('LEFT','predict'),('INNER','practice')]:self.assertEqual(con.execute(f'SELECT COUNT(*) FROM e {kind} JOIN d ON e.dept_id=d.id').fetchone()[0],answer('sql-left-join',suffix))
        self.assertEqual(len(labs.join_frames([{'k':1},{'k':2},{'k':None}],[{'k':1},{'k':1},{'k':None}],'k','k',kind='left')['pairs']),4)
    def test_round_robin(self):
        r=labs.round_robin_frames([['P1',0,5],['P2',1,3]],2);self.assertEqual(r['frames'][1]['process'],'P2');self.assertEqual(r['metrics']['P2']['completion'],answer('os-round-robin','practice'));self.assertEqual(r['metrics']['P1']['waiting'],answer('os-round-robin','transfer'))
    def test_percentages(self):
        r=labs.percentage_frames(500,[20,-20]);self.assertEqual(r[-1]['decimal'],answer('apt-successive','predict'));self.assertEqual((r[-1]['decimal']-500)/500*100,-4)
    def test_reasoning(self):
        valid=[x for x in itertools.permutations('ABCD') if x.index('A')<x.index('B')<x.index('C') and x.index('D')<x.index('C')];self.assertEqual(len(valid),answer('reasoning-order','transfer'));self.assertTrue(all(x.index('A')<x.index('C') for x in valid))
    def test_python_alias(self):
        a=[[1],[2]];b=a.copy();b[0].append(9);b.append([3]);self.assertEqual(str(a).replace(' ',''),answer('python-alias','predict'))
    def test_lab_parameters(self):
        for p in P:
            for a in p['activities']:
                if not a.get('simulation_engine_id'):continue
                v=a['parameters'];kind=v['kind']
                if kind=='program':
                    s=pm.initialize(pm.loop_program(v['limit'],v['inclusive'])) if v['scenario']=='loop' else pm.initialize(pm.binary_search_program(),{'a':v['a'],'target':v['target']});self.assertEqual(pm.public_view(pm.run(s))['status'],'halted')
                else:
                    view=labs.laboratory_view(kind,v,0);self.assertGreater(view['total'],0)
                    while 'step_forward' in view['allowed_actions']:view=labs.laboratory_action(kind,v,view['cursor'],'step_forward')
                    self.assertEqual(view['cursor'],view['total']-1)
if __name__=='__main__':unittest.main(verbosity=2)
