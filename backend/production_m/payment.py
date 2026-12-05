"""Verified event intake for a host-owned transaction. No entitlement writes."""
import hashlib,hmac,json,re

def intake(raw,signature,event_id,secret):
    if not isinstance(raw,bytes) or not 0<len(raw)<=262144 or not isinstance(secret,bytes) or not secret: raise ValueError('invalid body or secret')
    if not isinstance(signature,str) or not re.fullmatch('[a-fA-F0-9]{64}',signature) or not hmac.compare_digest(hmac.new(secret,raw,hashlib.sha256).hexdigest(),signature.lower()): raise ValueError('invalid signature')
    if not isinstance(event_id,str) or not re.fullmatch('[A-Za-z0-9_-]{1,128}',event_id): raise ValueError('invalid event id')
    event=json.loads(raw)
    if not isinstance(event,dict) or not isinstance(event.get('event'),str): raise ValueError('invalid event')
    return {'event_id':event_id,'body_sha256':hashlib.sha256(raw).hexdigest(),'event_type':event['event'],'payload':event,'requires_provider_reconciliation':True}

def replay_status(previous,new):
    if previous is None: return 'new'
    if previous['event_id']!=new['event_id'] or previous['body_sha256']!=new['body_sha256']: raise ValueError('conflicting event')
    return 'duplicate'
