import unittest
from fastapi import FastAPI, HTTPException, Header
from fastapi.testclient import TestClient
from app.services.learning_studio.host_h import make_router
from app.services.learning_studio.discovery_g import StaleRevision
class Catalog:
 def list(self):return [{'id':'yes'},{'id':'no'}]
class Store:
 catalog=Catalog()
 async def authorize(self,c,u,m):return m=='yes'
 async def start(self,c,u,m):return {'owner':u,'mission':m}
 async def view(self,c,u,s):return {'owner':u,'id':s}
 async def act(self,c,u,s,r,k,a,ch):
  if r!=0:raise StaleRevision('stale')
  return {'revision':1,'action':a,'owner':u}
async def auth(authorization:str=Header(default='')):
 if authorization!='Bearer test':raise HTTPException(401)
 return 'student'
async def conn():return None
async def plan(c,u):return {'items':[{'id':'x','title':'Practice','answer':'secret'}],'next_action_id':'x','private':'secret'}
class TestHost(unittest.TestCase):
 def setUp(self):
  app=FastAPI();app.include_router(make_router(Store(),auth,conn,plan));self.c=TestClient(app);self.h={'Authorization':'Bearer test'}
 def test_auth(self):self.assertEqual(self.c.get('/discovery/missions').status_code,401)
 def test_list(self):
  r=self.c.get('/discovery/missions',headers=self.h);self.assertEqual(r.json(),[{'id':'yes'}]);self.assertEqual(r.headers['cache-control'],'no-store')
 def test_start(self):self.assertEqual(self.c.post('/discovery/session',headers=self.h,json={'mission_id':'yes','user':'attacker'}).json()['owner'],'student')
 def test_action(self):
  b={'revision':0,'request_id':'request-1','action':'hint'};self.assertEqual(self.c.post('/discovery/session/id',headers=self.h,json=b).json()['revision'],1);b['revision']=1;self.assertEqual(self.c.post('/discovery/session/id',headers=self.h,json=b).status_code,409)
 def test_strict_revision(self):self.assertEqual(self.c.post('/discovery/session/id',headers=self.h,json={'revision':True,'request_id':'request-1','action':'hint'}).status_code,422)
 def test_journey(self):self.assertEqual(self.c.get('/discovery/journey',headers=self.h).json(),{'items':[{'id':'x','title':'Practice'}],'next_action_id':'x'})
