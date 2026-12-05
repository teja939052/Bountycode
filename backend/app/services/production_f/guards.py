"""Pure production boundary checks. Host owns transactions and authorization."""
import hashlib,hmac,json,re
from datetime import datetime,timezone
from uuid import UUID
class GuardError(ValueError): pass

def trusted(record):
    return record.get('trust_status')=='TRUSTED' and record.get('publication_status')=='PUBLISHED'

def authorize_encounter(user_id,encounter,content,now):
    if not user_id or encounter.get('user_id')!=user_id: raise GuardError('encounter unavailable')
    if encounter.get('status')!='active' or not trusted(content): raise GuardError('encounter unavailable')
    if not encounter.get('content_id') or encounter['content_id']!=content.get('id'): raise GuardError('encounter unavailable')
    expiry=encounter.get('expires_at')
    if not isinstance(expiry,datetime) or expiry.tzinfo is None or now.tzinfo is None or expiry<=now: raise GuardError('encounter unavailable')
    return encounter['id']

def submission_payload(encounter_id,answer,key):
    if not isinstance(answer,str) or not answer.strip() or len(answer.encode('utf-8'))>8000: raise GuardError('invalid answer')
    try: UUID(key); UUID(encounter_id)
    except (TypeError,ValueError,AttributeError): raise GuardError('invalid identifier') from None
    payload={'encounter_id':str(UUID(encounter_id)),'answer':answer}
    fingerprint=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    return {'idempotency_key':str(UUID(key)),'payload':payload,'fingerprint':fingerprint}

def verify_webhook(raw,signature,secret):
    if not isinstance(raw,bytes) or not 0<len(raw)<=262144 or not isinstance(secret,bytes) or not secret: raise GuardError('invalid webhook')
    if not isinstance(signature,str) or not re.fullmatch('[0-9a-fA-F]{64}',signature): raise GuardError('invalid signature')
    expected=hmac.new(secret,raw,hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,signature.lower()): raise GuardError('invalid signature')
    try: event=json.loads(raw)
    except (ValueError,UnicodeError): raise GuardError('invalid event') from None
    if not isinstance(event,dict) or not isinstance(event.get('event'),str): raise GuardError('invalid event')
    return event

def verify_order_checkout(server_order_id,payment_id,signature,secret):
    if not all(isinstance(x,str) and re.fullmatch('[A-Za-z0-9_]{1,128}',x) for x in (server_order_id,payment_id)): raise GuardError('invalid identifiers')
    if not isinstance(secret,bytes) or not secret or not isinstance(signature,str) or not re.fullmatch('[0-9a-fA-F]{64}',signature): raise GuardError('invalid signature')
    expected=hmac.new(secret,(server_order_id+'|'+payment_id).encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,signature.lower()): raise GuardError('invalid signature')
    # Signature alone never grants entitlement: fetch and reconcile captured payment server-side.
    return True

def validate_captured_payment(payment,order):
    amount=order.get('amount'); currency=order.get('currency')
    if type(amount) is not int or amount<=0 or not isinstance(currency,str) or not order.get('id') or not payment.get('id'): raise GuardError('invalid order')
    if payment.get('order_id')!=order['id'] or payment.get('status')!='captured' or type(payment.get('amount')) is not int or payment['amount']!=amount or payment.get('currency')!=currency: raise GuardError('payment mismatch')
    return payment['id']

def judge_request(language,source,test_id,allowed_test_ids):
    if language not in {'c','cpp','python','java'} or not isinstance(source,str) or not source.strip() or len(source.encode('utf-8'))>65536 or test_id not in allowed_test_ids: raise GuardError('invalid judge request')
    return {'language':language,'source':source,'test_id':test_id} # host resolves private tests, isolated external judge only
