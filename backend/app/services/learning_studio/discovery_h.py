"""PostgreSQL coaching persistence. Host owns authentication and transaction.
No grades, mastery, rewards or scheduler writes. Requires asyncpg-compatible connection.
"""
import json, hashlib
from dataclasses import asdict
from .discovery_g import Session, DiscoveryError

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def restore(raw):
    d=json.loads(raw) if isinstance(raw,str) else dict(raw)
    d['observations']=tuple(d['observations'])
    if d['last_request'] is not None: d['last_request']=tuple(d['last_request'])
    return Session(**d)

class CoachingStore:
    def __init__(self, catalog, authorize):
        self.catalog=catalog
        self.authorize=authorize # async (connection, authenticated_user, mission_id) -> bool
    async def start(self,conn,user,mission):
        async with conn.transaction():
            if not await self.authorize(conn,user,mission): raise DiscoveryError('unavailable')
            s=self.catalog.start(mission,user,preview=False)
            await conn.execute('INSERT INTO bc_discovery_session(id,owner,mission,state,expires_at) VALUES($1,$2,$3,$4::jsonb,now()+interval \'24 hours\')',s.id,user,mission,json.dumps(asdict(s)))
            return self.catalog.view(s,user)
    async def _load(self,conn,user,sid):
        row=await conn.fetchrow('SELECT state,mission FROM bc_discovery_session WHERE id=$1 AND owner=$2 AND revoked_at IS NULL AND expires_at>now() FOR UPDATE',sid,user)
        if not row or not await self.authorize(conn,user,row['mission']): raise DiscoveryError('unavailable')
        s=restore(row['state']); self.catalog.view(s,user)
        return s
    async def view(self,conn,user,sid):
        async with conn.transaction():
            return self.catalog.view(await self._load(conn,user,sid),user)
    async def act(self,conn,user,sid,revision,request_id,action,choice=None):
        if type(revision) is not int or not isinstance(request_id,str) or not 8<=len(request_id)<=128 or not isinstance(action,str) or len(action)>16 or (choice is not None and (not isinstance(choice,str) or len(choice)>128)): raise DiscoveryError('invalid request')
        fp=digest([revision,action,choice])
        async with conn.transaction():
            s=await self._load(conn,user,sid)
            old=await conn.fetchrow('SELECT fingerprint,response FROM bc_discovery_request WHERE session_id=$1 AND request_id=$2',sid,request_id)
            if old:
                if old['fingerprint']!=fp: raise DiscoveryError('request conflict')
                return json.loads(old['response']) if isinstance(old['response'],str) else old['response']
            updated=self.catalog.apply(s,user,revision,request_id,action,choice)
            response=self.catalog.view(updated,user)
            await conn.execute('UPDATE bc_discovery_session SET state=$2::jsonb WHERE id=$1',sid,json.dumps(asdict(updated)))
            await conn.execute('INSERT INTO bc_discovery_request(session_id,request_id,fingerprint,response) VALUES($1,$2,$3,$4::jsonb)',sid,request_id,fp,json.dumps(response))
            return response

def coaching_context(session, catalog, user):
    """Allowlisted context for deterministic tutor; never send private keys to model."""
    v=catalog.view(session,user)
    return {k:v[k] for k in ('title','purpose','stage_number','feedback','captain_byte','hints_used','attempts','complete') if k in v}
