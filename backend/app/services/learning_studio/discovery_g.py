"""Pure discovery coaching state machine. No canonical writes or mastery inference.
Host must authenticate, authorize, persist and CAS session state. Never serve draft data in production.
"""
from dataclasses import dataclass, replace
from pathlib import Path
import json, secrets, hashlib, random
from typing import Mapping

class DiscoveryError(ValueError): pass
class StaleRevision(DiscoveryError): pass

@dataclass(frozen=True)
class Session:
    id: str
    user_id: str
    mission_id: str
    version: str
    preview: bool
    revision: int = 0
    stage: int = 0
    hints: int = 0
    attempts: int = 0
    solved: bool = False
    complete: bool = False
    feedback: str = ''
    # Observation candidates only. Wrong choices are not diagnosed misconceptions.
    observations: tuple = ()
    last_request: tuple | None = None

class Catalog:
    def __init__(self, missions, keys):
        self.missions={m['id']:m for m in missions}; self.keys={m['id']:m for m in keys}
        if len(self.missions)!=len(missions) or len(self.keys)!=len(keys) or self.missions.keys()!=self.keys.keys(): raise DiscoveryError('invalid catalog IDs')
        self.versions={}
        for mid,m in self.missions.items():
            k=self.keys[mid]
            if len(m['stages'])!=4 or len(k['stages'])!=4: raise DiscoveryError('invalid stage count')
            for s,ks in zip(m['stages'],k['stages']):
                ids=[o['id'] for o in s['options']]
                if s['id']!=ks['id'] or len(ids)!=len(set(ids)) or set(ids)!=set(ks['options']) or sum(v['correct'] is True for v in ks['options'].values())!=1 or len(ks['hints'])!=2: raise DiscoveryError('invalid stage schema')
            self.versions[mid]=hashlib.sha256(json.dumps([m,k],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    @classmethod
    def load(cls,root):
        p=Path(root); return cls(json.loads((p/'missions.json').read_text()),json.loads((p/'keys.private.json').read_text()))
    def eligible(self,m,preview=False):
        return preview or (m.get('trust_status')=='TRUSTED' and m.get('publication_status')=='PUBLISHED' and isinstance(m.get('canonical_skill_id'),str) and bool(m['canonical_skill_id'].strip()))
    def list(self,preview=False):
        return [{k:m[k] for k in ('id','planning_id','title','purpose','lab')} for m in self.missions.values() if self.eligible(m,preview)]
    def start(self,mission_id,user_id,*,preview=False):
        m=self.missions.get(mission_id)
        if not user_id or not m or not self.eligible(m,preview): raise DiscoveryError('mission unavailable')
        return Session(secrets.token_urlsafe(24),user_id,mission_id,self.versions[mission_id],preview)
    def _validate(self,s,user_id):
        m=self.missions.get(s.mission_id)
        if not user_id or s.user_id!=user_id or not m or not self.eligible(m,s.preview) or self.versions[s.mission_id]!=s.version: raise DiscoveryError('session unavailable')
        return m,self.keys[s.mission_id]
    def view(self,s,user_id):
        m,k=self._validate(s,user_id)
        out=dict(id=s.id,mission_id=m['id'],title=m['title'],purpose=m['purpose'],lab=m['lab'],revision=s.revision,stage_number=min(s.stage+1,4),stage_count=4,complete=s.complete,solved=s.solved,feedback=s.feedback,preview=s.preview,hints_used=s.hints,attempts=s.attempts)
        if s.complete:
            out['summary']={'activities_completed':4,'first_choice_successes':sum(o['correct'] and o['attempt']==1 for o in s.observations),'assisted_stages':sum(any(o['stage']==i and o['hints']>0 for o in s.observations) for i in range(4)),'meaning':'Coaching session only; not mastery, readiness, or assessment evidence.'}
            return out
        stage=m['stages'][s.stage]; key=k['stages'][s.stage]
        opts=list(stage['options']); random.Random(f'{s.id}:{stage["id"]}').shuffle(opts)
        out['activity']={**stage,'options':opts};out['hints']=key['hints'][:s.hints];out['can_hint']=not s.solved and s.hints<len(key['hints']);out['captain_byte']=self.coach(s,stage)
        return out
    def coach(self,s,stage):
        if s.solved: return 'You resolved this decision. Explain the reason to yourself, then continue.'
        if s.attempts: return 'Inspect the specific consequence of your last choice. Try a different decision using that feedback.'
        if stage['kind']=='transfer': return 'This is a new scenario. Try independently first; hints remain available if needed.'
        return {'discover':'Observe the initial state. What choice best satisfies the goal?','contrast':'Compare this situation with the earlier one. Which assumption has changed?','apply':'Use the concept to predict the next state.'}[stage['kind']]
    def apply(self,s,user_id,revision,request_id,action,choice=None):
        _,k=self._validate(s,user_id)
        if type(revision) is not int or not isinstance(request_id,str) or not 8<=len(request_id)<=128 or action not in ('hint','choose','next') or (action!='choose' and choice is not None): raise DiscoveryError('invalid request')
        fingerprint=(request_id,revision,action,choice)
        if s.last_request and s.last_request[0]==request_id:
            if s.last_request!=fingerprint: raise DiscoveryError('request id conflict')
            return s
        if revision!=s.revision: raise StaleRevision('refresh session')
        if s.complete: raise DiscoveryError('session complete')
        ks=k['stages'][s.stage]; base={'revision':s.revision+1,'last_request':fingerprint}
        if action=='hint':
            if s.solved or s.hints>=len(ks['hints']): raise DiscoveryError('hint unavailable')
            return replace(s,**base,hints=s.hints+1)
        if action=='next':
            if not s.solved: raise DiscoveryError('resolve current stage first')
            return replace(s,**base,stage=s.stage+1,hints=0,attempts=0,solved=False,complete=s.stage==3,feedback='')
        if s.solved or not isinstance(choice,str) or choice not in ks['options'] or s.attempts>=30: raise DiscoveryError('choice unavailable')
        o=ks['options'][choice]; obs={'stage':s.stage,'kind':('discover','contrast','apply','transfer')[s.stage],'choice':choice,'correct':o['correct'],'candidate_signal':o['signal'] if not o['correct'] else None,'hints':s.hints,'attempt':s.attempts+1,'scope':'coaching_only'}
        return replace(s,**base,attempts=s.attempts+1,solved=o['correct'],feedback=o['feedback'],observations=s.observations+(obs,))

def journey_projection(canonical: Mapping):
    """Display server-owned plan verbatim; never select or reorder activities."""
    allowed={'plan_id','date','goal_label','next_action_id','items','as_of'}
    result={k:canonical[k] for k in allowed if k in canonical}
    if not isinstance(result.get('items'),list): raise DiscoveryError('canonical plan missing items')
    # Explicit field allowlist; private answers and raw learner signals are not rendered.
    item_fields={'id','title','description','duration_minutes','status','reason','kind'}
    result['items']=[{k:v for k,v in x.items() if k in item_fields} for x in result['items']]
    if result.get('next_action_id') is not None and not any(x.get('id')==result['next_action_id'] for x in result['items']): raise DiscoveryError('canonical next action absent')
    return result
