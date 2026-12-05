"""Authenticated host router factory. Host must supply real auth, DB and canonical services.
No implicit preview, scoring, payment entitlement or progression writes.
"""
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, StrictInt, StrictStr, Field
from typing import Literal, Optional
from .discovery_g import DiscoveryError, StaleRevision, journey_projection

class Start(BaseModel):
    mission_id: StrictStr = Field(max_length=128)
class Act(BaseModel):
    revision: StrictInt = Field(ge=0)
    request_id: StrictStr = Field(min_length=8,max_length=128)
    action: Literal['hint','choose','next']
    choice: Optional[StrictStr] = Field(default=None,max_length=128)

def make_router(store, authenticate, connection, canonical_plan):
    router=APIRouter(prefix='/discovery',tags=['discovery'])
    def owner(user):
        if not isinstance(user,str) or not user.strip(): raise HTTPException(401,'authentication required')
        return user
    async def call(fn,*args):
        try: return await fn(*args)
        except StaleRevision: raise HTTPException(409,'refresh session') from None
        except DiscoveryError: raise HTTPException(400,'action unavailable') from None
    def private(response): response.headers['Cache-Control']='no-store'
    @router.get('/missions')
    async def missions(response:Response,user=Depends(authenticate),conn=Depends(connection)):
        private(response); u=owner(user)
        return [m for m in store.catalog.list() if await store.authorize(conn,u,m['id'])]
    @router.post('/session')
    async def start(body:Start,response:Response,user=Depends(authenticate),conn=Depends(connection)):
        private(response); return await call(store.start,conn,owner(user),body.mission_id)
    @router.get('/session/{sid}')
    async def view(sid:str,response:Response,user=Depends(authenticate),conn=Depends(connection)):
        private(response); return await call(store.view,conn,owner(user),sid)
    @router.post('/session/{sid}')
    async def act(sid:str,body:Act,response:Response,user=Depends(authenticate),conn=Depends(connection)):
        private(response); return await call(store.act,conn,owner(user),sid,body.revision,body.request_id,body.action,body.choice)
    @router.get('/journey')
    async def journey(response:Response,user=Depends(authenticate),conn=Depends(connection)):
        private(response); return journey_projection(await canonical_plan(conn,owner(user)))
    return router
