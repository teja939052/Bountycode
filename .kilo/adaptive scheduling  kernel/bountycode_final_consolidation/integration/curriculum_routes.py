"""Repository adapter for the existing disabled learning_studio preview flag.
Register once; never mount as a production or public learning surface.
"""
from typing import Any
from secrets import randbits
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.middleware.auth import get_current_user
from app.routes.learning_studio import identity
from app.services.learning_studio import journey
from app.services.learning_studio.workshop_store import WorkshopStore

router=APIRouter(prefix='/api/learning-studio/curriculum',tags=['studio-curriculum'])
store=WorkshopStore(start_fn=journey.start,act_fn=journey.act,view_fn=journey.view,limit=500,ttl=1800)
class Start(BaseModel):
    selection:str=Field(min_length=1,max_length=128)
class Read(BaseModel):
    session:str=Field(min_length=1,max_length=64)
class Action(Read):
    action:str=Field(min_length=1,max_length=32)
    value:dict[str,Any]
    idempotency_key:str=Field(min_length=1,max_length=128)
@router.post('/catalog')
async def catalog(user=Depends(get_current_user)):
    identity(user);return journey.catalog()
@router.post('/start')
async def start(req:Start,user=Depends(get_current_user)):
    owner=identity(user)
    try:return store.create(owner,req.selection,randbits(32))
    except (ValueError,TypeError) as exc:raise HTTPException(400,str(exc)) from exc
@router.post('/view')
async def read(req:Read,user=Depends(get_current_user)):
    owner=identity(user)
    try:return store.read(owner,req.session)
    except KeyError as exc:raise HTTPException(404,'Session not found') from exc
@router.post('/action')
async def action(req:Action,user=Depends(get_current_user)):
    owner=identity(user)
    try:return store.action(owner,req.session,req.action,req.value,req.idempotency_key)
    except KeyError as exc:raise HTTPException(404,'Session not found') from exc
    except (ValueError,TypeError) as exc:raise HTTPException(409 if 'conflict' in str(exc).lower() else 400,str(exc)) from exc
