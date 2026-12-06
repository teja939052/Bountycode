import unittest
from app.services.learning_studio.preparation_d import *
T={'trust_status':'TRUSTED','publication_status':'PUBLISHED'}
class Tests(unittest.TestCase):
 def setUp(self):
  self.p={'id':'array','title':'Arrays','description':'Scan','planning_ids':['a','b'],**T};self.s={'s':T};self.r={'company':'TCS','skill_id':'s','weight':1,'source_url':'https://example.invalid','reviewed_at':'2026-01-01','role':'test','cycle':'test',**T}
 def test_draft(self): self.assertEqual(project_pathways([{**self.p,'trust_status':'UNVERIFIED'}],{'a':'s'},self.s,{}),[])
 def test_no_mapping(self): self.assertEqual(project_pathways([self.p],{},self.s,{}),[])
 def test_no_skill(self): self.assertEqual(project_pathways([self.p],{'a':'s'},{},{}),[])
 def test_unpublished(self): self.assertEqual(project_pathways([self.p],{'a':'s'},{'s':{**T,'publication_status':'UNPUBLISHED'}},{}),[])
 def test_dedup(self): self.assertEqual(project_pathways([self.p],{'a':'s','b':'s'},self.s,{'s':3})[0]['mastery_counts'],[0,0,0,1,0,0])
 def test_missing_progress(self): self.assertEqual(project_pathways([self.p],{'a':'s'},self.s,{})[0]['measured_count'],0)
 def test_bool(self): self.assertEqual(project_pathways([self.p],{'a':'s'},self.s,{'s':True})[0]['measured_count'],0)
 def test_company_empty(self): self.assertIsNone(company_projection('TCS',[],self.s,{})['coverage'])
 def test_company_missing_source(self): self.assertEqual(company_projection('TCS',[{**self.r,'source_url':''}],self.s,{})['status'],'RESEARCH_REQUIRED')
 def test_company_wrong(self): self.assertEqual(company_projection('Other',[self.r],self.s,{})['status'],'RESEARCH_REQUIRED')
 def test_company_known(self): self.assertEqual(company_projection('TCS',[self.r],self.s,{'s':40})['coverage'],100)
 def test_company_unknown(self): self.assertEqual(company_projection('TCS',[self.r],self.s,{})['coverage'],0)
 def test_company_bad_score(self): self.assertIsNone(company_projection('TCS',[self.r],self.s,{'s':float('nan')})['requirements'][0]['readiness'])
 def test_company_duplicate(self): self.assertIsNone(company_projection('TCS',[self.r,self.r],self.s,{})['coverage'])
 def test_company_invalid_weight(self): self.assertIsNone(company_projection('TCS',[{**self.r,'weight':-1}],self.s,{})['coverage'])
 def test_language(self): self.assertEqual(len(filter_catalog([self.p,{'id':'language-c','title':'C'},{'id':'language-java','title':'Java'}],'c')),2)
 def test_search(self): self.assertEqual(filter_catalog([self.p],'c','missing'),[])
 def test_bad_language(self):
  with self.assertRaises(ValueError):filter_catalog([], 'rust')
 def test_candidates(self):
  q={'id':'q','skill_id':'s','family_id':'f',**T}; self.assertEqual(practice_candidates([q,{**q,'id':'r'}],{'s'},set()),['q'])
 def test_seen(self): self.assertEqual(practice_candidates([{'id':'q','skill_id':'s','family_id':'f',**T}],{'s'},{'f'}),[])
 def test_untrusted_candidate(self): self.assertEqual(practice_candidates([{'id':'q','skill_id':'s','family_id':'f',**T,'trust_status':'UNVERIFIED'}],{'s'},set()),[])
if __name__=='__main__':unittest.main()
