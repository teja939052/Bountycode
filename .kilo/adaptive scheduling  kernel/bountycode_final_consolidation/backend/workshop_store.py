"""Bounded, owner-scoped preview only. Not a durable production session store."""
from collections import OrderedDict
from copy import deepcopy
from threading import RLock
from time import monotonic
from uuid import uuid4
import json
from .workshop import start as workshop_start,act as workshop_act,view as workshop_view

class WorkshopStore:
    def __init__(self,start_fn=None,act_fn=None,view_fn=None,limit=500,ttl=1800):
        self.start_fn=start_fn or workshop_start;self.act_fn=act_fn or workshop_act;self.view_fn=view_fn or workshop_view
        self.limit=limit;self.ttl=ttl;self.sessions={};self.lock=RLock()
    def create(self,owner,family,seed):
        if not owner:raise ValueError('Missing authenticated identity')
        with self.lock:
            now=monotonic();self.sessions={k:v for k,v in self.sessions.items() if v['expires']>now}
            if len(self.sessions)>=self.limit:raise ValueError('Preview capacity reached')
            sid=uuid4().hex;state=self.start_fn(family,seed);self.sessions[sid]={'owner':owner,'state':state,'expires':now+self.ttl,'keys':OrderedDict()}
            return {'session':sid,**self.view_fn(state)}
    def action(self,owner,sid,action,value,key):
        if not owner or not isinstance(key,str) or not 1<=len(key)<=128:raise ValueError('Identity and idempotency key required')
        fingerprint=json.dumps([action,value],sort_keys=True,allow_nan=False,separators=(',',':'))
        if len(fingerprint)>4096:raise ValueError('Payload too large')
        with self.lock:
            entry=self.sessions.get(sid)
            if not entry or entry['owner']!=owner or entry['expires']<=monotonic():raise KeyError('Session not found')
            keys=entry['keys']
            if key in keys:
                old,result=keys[key]
                if old!=fingerprint:raise ValueError('Idempotency key conflict')
                return deepcopy(result)
            if len(keys)>=500:raise ValueError('Preview action limit reached; start a new session')
            state=self.act_fn(entry['state'],action,value);result={'session':sid,**self.view_fn(state)}
            entry['state']=state;keys[key]=(fingerprint,deepcopy(result));return result

    def read(self,owner,sid):
        with self.lock:
            entry=self.sessions.get(sid)
            if not owner or not entry or entry['owner']!=owner or entry['expires']<=monotonic():raise KeyError('Session not found')
            return {'session':sid,**deepcopy(self.view_fn(entry['state']))}
