import unittest,sqlite3
from app.services.learning_studio.expansion import CASES,SPECS,model
from app.services.learning_studio.engine import FAMILIES,task,public_task
from app.services.learning_studio.session import start,act,view
class ExpansionTests(unittest.TestCase):
  def test_known(self):
   self.assertEqual(len(SPECS),78)
   for f,(p,a) in CASES.items():
    with self.subTest(f=f):self.assertEqual(model(f,p)['answer'],a)
  def test_bounds(self):
   for f in SPECS:
    s=start(f,17)
    with self.assertRaises(ValueError):act(s,'inputs',[True]*len(s['scene']['inputs']))
  def test_sql_oracle(self):
   with sqlite3.connect(':memory:') as db:
    db.execute('create table t(v)');db.executemany('insert into t values (?)',[(1,),(2,),(1,),(3,)])
    self.assertEqual(model('sql_distinct',[1,2,1,3])['answer'],len(db.execute('select distinct v from t').fetchall()))
    self.assertEqual(model('sql_cross',[4,4])['answer'],len(db.execute('select * from t cross join t as b').fetchall()))
    self.assertEqual(model('sql_union_all',[4,4])['answer'],len(db.execute('select v from t union all select v from t').fetchall()))
    self.assertEqual(model('sql_offset',[4,2,3])['answer'],len(db.execute('select v from t order by v limit 3 offset 2').fetchall()))
  def test_repair(self):
   s=act(start('apt_cuboid',17),'challenge');s=act(s,'answer',-1);s=act(s,'answer',-1);self.assertEqual(s['phase'],'repair_lab')
   while not s['scene']['done']:s=act(s,'step')
   s=act(s,'retest');self.assertEqual(s['phase'],'challenge');self.assertNotIn('answer',view(s)['task']);s=act(s,'answer',s['task']['answer']);self.assertEqual(view(s)['independent_successes'],1)

if __name__ == '__main__':unittest.main()
