import unittest
from app.services.learning_studio.domains import model, META, initial, transition, task
from app.services.learning_studio.engine import public_task, feedback
from app.services.learning_studio.session import start, act, view
from app.services.learning_studio.mock import create, answer, public
class DomainTests(unittest.TestCase):
  def test_known_results(self):
   cases=[('ratio',[2,3,10],20),('average',[2,3,10,20],80),('profit',[10,20],120000),('interest',[10,10,2],120000),('compound',[10,10,2],121000),('work_rate',[4,6],5),('speed',[20,30,2],100),('mixture',[2,10,3,20],80),('combinations',[5,2],10),('probability',[2,4],3),('data_interpretation',[1,2,3],6),('number_series',[1,3,4],13),('directions',[3,4,5],-2),('ranking',[3,4],5),('syllogism',[0,3,2],1),('boolean_logic',[1,1,2],0),('pseudo_nested',[2,3,4],24),('pseudo_branch',[3,4,2],1),('sql_filter',[4,1,0],2),('sql_join',[2,0,1],4),('sql_group',[5,3,2],1),('sql_null',[2,3,1],2),('db_keys',[1,1,2,2],1),('os_fcfs',[3,5,2],3),('os_rr',[3,5,2,2],5),('os_fifo',[2,1,2,3],7),('cn_subnet',[26],62),('cn_latency',[10,3,2],6),('c_integer',[7,3],2),('cpp_overload',[1,3,25],25),('python_slice',[1,6,2],3),('java_dispatch',[0,4,25],4),('testing_boundary',[3,5,5],1),('verbal_agreement',[0,1,0],0),('git_ancestry',[3,0,2],1)]
   valid={f for f,_,_ in cases if f in META}
   self.assertGreater(len(valid),0)
   for f,p,a in [(f,p,a) for f,p,a in cases if f in META]:
    with self.subTest(f=f):self.assertEqual(model(f,p)['answer'],a)
    def test_input_bounds(self):
        for f in META:
            s=initial(f,2)
            with self.assertRaises(ValueError):transition(s,'inputs',[True]*len(s['inputs']))
    def test_repair_retest(self):
        s=act(start('ratio',12),'challenge');s=act(s,'answer',-1);self.assertEqual(s['phase'],'probe');s=act(s,'answer',-1);self.assertEqual(s['phase'],'repair_lab');old=s['task']['prompt'];self.assertIsNone(view(s)['task']);self.assertEqual(view(s)['independent_successes'],0)
        with self.assertRaises(ValueError):act(s,'retest')
        while not s['scene']['done']:s=act(s,'step')
        s=act(s,'retest');self.assertNotEqual(s['task']['prompt'],old);s=act(s,'answer',s['task']['answer']);self.assertEqual(view(s)['independent_successes'],1)
    def test_mock_private_and_scoring(self):
        s=act(start('ratio',2),'mock_start');self.assertNotIn('answer',view(s)['mock']['task'])
        for i in range(6):
            t=s['mock']['tasks'][i];s=act(s,'mock_answer',t['answer']);v=view(s)['mock'];self.assertEqual('review' in v,i==5)
        self.assertEqual(v['score'],6);self.assertEqual(view(s)['evidence_count'],0)
    def test_no_private_fields(self):
        for f in META:
            t=task(f,10,1);self.assertFalse(set(public_task(t))&{'answer','inputs','hypotheses','hint','explanation','id'})
if __name__=='__main__':unittest.main()
