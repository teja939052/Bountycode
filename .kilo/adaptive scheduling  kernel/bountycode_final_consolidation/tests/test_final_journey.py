import unittest,random,json,itertools,math,concurrent.futures
from pathlib import Path
from unittest.mock import patch
from backend import engine,journey,scenario_runtime,workshop,deep_experiments,domains
from backend.workshop_store import WorkshopStore

class DeepModels(unittest.TestCase):
    def test_fixed_fixtures(self):
        self.assertEqual(len(deep_experiments.SPECS),11)
        for f,(p,expected) in deep_experiments.CASES.items():
            with self.subTest(f=f):
                self.assertEqual(domains.model(f,p)['answer'],expected)
                s=domains.initial(f,1);s=domains.transition(s,'inputs',p)
                for i in range(50):
                    if s['done']:break
                    s=domains.transition(s,'step')
                self.assertTrue(s['done'])
    def test_independent_oracles(self):
        rng=random.Random(7)
        for _ in range(100):
            p=[rng.randint(1,20) for _ in range(5)];edges=[(0,1),(0,2),(1,2),(1,3),(2,3)];totals=[]
            for subset in itertools.combinations(range(5),3):
                seen={0}
                for _ in range(3):
                    for i in subset:
                        u,v=edges[i]
                        if u in seen or v in seen:seen.update((u,v))
                if len(seen)==4:totals.append(sum(p[i] for i in subset))
            self.assertEqual(domains.model('deep_mst',p)['answer'],min(totals))
            a,b=[rng.randint(100,999) for _ in range(2)];sub=lambda s:{''.join(c) for k in range(4) for c in itertools.combinations(s,k)}
            self.assertEqual(domains.model('deep_lcs',[a,b])['answer'],max(map(len,sub(str(a))&sub(str(b)))))
            arr=[rng.randint(-5,20) for _ in range(4)];l,r=rng.randint(1,2),rng.randint(3,4)
            self.assertEqual(domains.model('deep_range',arr+[l,r])['answer'],sum(arr[l-1:r]))
            q=[rng.randint(1,20) for _ in range(4)]
            self.assertEqual(domains.model('deep_answer_search',q)['answer'],min(max(sum(q[:i]),sum(q[i:])) for i in range(1,4)))
            a,n,m=rng.randint(0,20),rng.randint(0,12),rng.randint(2,20)
            self.assertEqual(domains.model('deep_modpow',[a,n,m])['answer'],pow(a,n,m))
            p=[rng.randint(-9,20) for _ in range(5)];k=rng.randint(2,4)
            self.assertEqual(domains.model('deep_deque',p+[k])['answer'],max(p[-k:]))
            init,a,b=rng.randint(0,20),rng.randint(1,5),rng.randint(1,5)
            self.assertEqual(domains.model('deep_race',[init,0,a,b])['answer'],init+b)
            self.assertEqual(domains.model('deep_race',[init,1,a,b])['answer'],init+a+b)

class JourneyTests(unittest.TestCase):
    @staticmethod
    def command(s,a,v=None):return journey.act(s,a,{'revision':s['revision'],'value':v})
    def child(self,s,a,v=None):return self.command(s,'activity',{'action':a,'value':v})
    def test_registry_coverage(self):
        c=journey.catalog();self.assertEqual(len(c['topics']),327);self.assertEqual(len(c['domains']),16);self.assertEqual(c['models'],162);self.assertEqual(c['workshops'],32);self.assertEqual(c['scenarios'],209)
        root=Path(__file__).resolve().parents[1];registry=json.loads((root/'frontend'/'registry.js').read_text().split('export const registry=')[1].strip().rstrip(';'));self.assertEqual(set(registry),set(engine.FAMILIES))
        self.assertEqual({r['ref'] for t in c['topics'] for r in t['activities']},{'m:'+k for k in engine.FAMILIES}|{'w:'+k for k in workshop.LESSONS}|{'s:'+k for k in scenario_runtime.LESSONS})
        for t in c['topics']:
            self.assertIsNone(t['canonical_skill_id']);self.assertEqual(t['trust_status'],'UNVERIFIED');self.assertEqual(t['publication_status'],'UNPUBLISHED');self.assertTrue(t['activities'])
    def test_every_topic_end_to_end(self):
        # Traverse every activity in every mapped topic, not only the first one.
        total=0
        for i,topic in enumerate(journey.TOPICS):
            s=journey.start(topic,313+i)
            while s['phase']!='review':
                self.assertRaises(ValueError,self.command,s,'advance')
                child=s['child'];kind,key=s['refs'][s['index']].split(':',1)
                if kind=='m':
                    # Start from public exploration and verify the separate challenge DTO.
                    s=self.child(s,'challenge');self.assertNotIn('answer',journey.view(s)['activity']['task']);s=self.child(s,'answer',s['child']['task']['answer'])
                    self.assertEqual(s['child']['phase'],'review')
                elif kind=='s':
                    s=self.child(s,'begin');s=self.child(s,'answer',s['child']['orders'][0].index(0));s=self.child(s,'answer',s['child']['orders'][1].index(0))
                else:
                    s=self.child(s,'begin');l=workshop.LESSONS[key]
                    for n in range(len(l['parts'])):s=self.child(s,'select',next(k for k,v in s['child']['mapping'].items() if v==n))
                    s=self.child(s,'submit');s=self.child(s,'answer',l['correct'])
                self.assertTrue(journey.view(s)['activity_done']);s=self.command(s,'advance');total+=1
            self.assertEqual(len(s['completed']),len(s['refs']));self.assertNotIn('activity',journey.view(s));self.assertRaises(ValueError,self.command,s,'advance')
        print(f'Completed {len(journey.TOPICS)} topic flows, {total} mapped activity visits')
    def test_wrong_hint_repair_and_assistance(self):
        t=next(t for t in journey.TOPICS.values() if t['activities'][0].startswith('s:'));s=journey.start(t['id'],2);s=self.child(s,'begin');s=self.child(s,'hint');s=self.child(s,'hint');self.assertRaises(ValueError,self.child,s,'hint');wrong=s['child']['orders'][0].index(1);s=self.child(s,'answer',wrong);self.assertEqual(s['child']['phase'],'repair');s=self.child(s,'continue');self.assertTrue(journey.view(s)['activity']['assisted']);s=self.child(s,'answer',s['child']['orders'][0].index(0));s=self.child(s,'answer',s['child']['orders'][1].index(0));self.assertEqual(journey.view(s)['activity']['independent_correct'],1)
    def test_assessments_all_domains(self):
        for domain in ['all',*journey.catalog()['domains']]:
            s=journey.start('assessment:'+domain,77)
            self.assertGreater(len(s['questions']),0)
            self.assertRaises(ValueError,self.command,s,'hint')
            while s['phase']=='assessment':
                self.assertNotIn('answer',journey.view(s)['question']);self.assertNotIn('review',journey.view(s));q=s['questions'][len(s['responses'])];s=self.command(s,'answer',q['answer'])
            self.assertEqual(journey.view(s)['score'],len(s['questions']))
    def test_expiry_and_unanswered(self):
        with patch('backend.journey.time.time',return_value=100):s=journey.start('assessment:all',3)
        with patch('backend.journey.time.time',return_value=s['deadline']+1):s=self.command(s,'answer',s['questions'][0]['answer'])
        v=journey.view(s);self.assertEqual(v['score'],0);self.assertTrue(all(q['response'] is None for q in v['review']))
    def test_career_flows(self):
        for key,p in journey.PROJECTS.items():
            s=journey.start('project:'+key,1);self.assertRaises(ValueError,self.command,s,'finish')
            for i in range(len(p['checks'])):s=self.command(s,'toggle',i)
            s=self.command(s,'finish');self.assertEqual(s['phase'],'review');self.assertTrue(journey.view(s)['manual_review'])
        for i in range(len(journey.INTERVIEWS)):
            s=journey.start('interview:'+str(i),1);self.assertNotIn('rubric',journey.view(s));s=self.command(s,'respond','A reproducible experiment checks a stated assumption.');self.assertNotIn('rubric',journey.view(s));s=self.command(s,'respond','I would test the relevant boundary and explain the tradeoffs.');self.assertEqual(s['phase'],'rubric');s=self.command(s,'toggle',0);s=self.command(s,'finish');self.assertTrue(journey.view(s)['self_assessed'])
    def test_owner_replay_revision_and_concurrent_commands(self):
        store=WorkshopStore(start_fn=journey.start,act_fn=journey.act,view_fn=journey.view);t=next(t for t in journey.TOPICS.values() if t['activities'][0].startswith('s:'));v=store.create('a',t['id'],1);sid=v['session'];payload={'revision':0,'value':{'action':'begin'}}
        with self.assertRaises(KeyError):store.read('b',sid)
        with self.assertRaises(KeyError):store.action('b',sid,'activity',payload,'x')
        def do(key):
            try:return store.action('a',sid,'activity',payload,key)
            except ValueError:return None
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(do,['k1','k2']))
        self.assertEqual(sum(x is not None for x in results),1);winner='k1' if results[0] else 'k2';old=next(x for x in results if x is not None);self.assertEqual(store.action('a',sid,'activity',payload,winner),old)
        with self.assertRaises(ValueError):store.action('a',sid,'activity',{'revision':1,'value':{'action':'hint'}},winner)
        self.assertEqual(store.read('a',sid)['revision'],1)
    def test_unknown_values(self):
        with self.assertRaises(ValueError):journey.start('made-up-family',1)
        with self.assertRaises(ValueError):journey.start('assessment:unknown',1)
        s=journey.start('assessment:all',0)
        with self.assertRaises(ValueError):journey.act(s,'answer',{'revision':True,'value':0})
        with self.assertRaises(ValueError):self.command(s,'answer',True)
