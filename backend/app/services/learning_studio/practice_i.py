"""Local editorial practice service. SQLite is preview-only, never production evidence."""
import sqlite3, secrets, json, time, hashlib
from contextlib import contextmanager
from .transfer_i import generate, FAMILIES

class PracticeError(ValueError): pass
class PreviewPractice:
    def __init__(self,path):
        self.path=path
        with self.connect() as c:
            c.executescript('CREATE TABLE IF NOT EXISTS practice(id TEXT PRIMARY KEY, owner TEXT NOT NULL, family TEXT NOT NULL, seed INTEGER NOT NULL, hints INTEGER NOT NULL DEFAULT 0, result TEXT, expires INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS request(id TEXT, request_id TEXT, fingerprint TEXT, response TEXT, PRIMARY KEY(id,request_id));')
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=10); c.row_factory=sqlite3.Row
        try:
            with c: yield c
        finally: c.close()
    def start(self,owner,family):
        if not owner or family not in FAMILIES: raise PracticeError('unavailable')
        sid=secrets.token_urlsafe(24); seed=secrets.randbits(62)
        with self.connect() as c:
            c.execute('INSERT INTO practice(id,owner,family,seed,expires) VALUES(?,?,?,?,?)',(sid,owner,family,seed,int(time.time())+86400))
        return {'id':sid,**generate(family,seed).public(),'preview':True,'hints':[]}
    def act(self,owner,sid,request_id,action,answer=None):
        if not isinstance(request_id,str) or not 8<=len(request_id)<=128 or action not in ('hint','submit') or (action=='hint' and answer is not None) or (action=='submit' and (type(answer) is not int or abs(answer)>10**9)): raise PracticeError('invalid request')
        fp=hashlib.sha256(json.dumps([action,answer]).encode()).hexdigest()
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE'); row=c.execute('SELECT * FROM practice WHERE id=? AND owner=? AND expires>?',(sid,owner,int(time.time()))).fetchone()
            if not row: raise PracticeError('unavailable')
            old=c.execute('SELECT * FROM request WHERE id=? AND request_id=?',(sid,request_id)).fetchone()
            if old:
                if old['fingerprint']!=fp: raise PracticeError('conflict')
                return json.loads(old['response'])
            if row['result'] is not None: raise PracticeError('already submitted')
            t=generate(row['family'],row['seed']); n=row['hints']
            if action=='hint':
                if n>=2: raise PracticeError('no more hints')
                out={'hints':list(t.hints[:n+1])}; c.execute('UPDATE practice SET hints=? WHERE id=?',(n+1,sid))
            else:
                correct=answer==t.answer; out={'correct':correct,'independent':n==0,'hints_used':n,'explanation':t.explanation,'answer':t.answer,'candidate_signal':None if correct else t.misconception,'scope':'editorial_preview_only'}
                c.execute('UPDATE practice SET result=? WHERE id=?',(json.dumps(out),sid))
            c.execute('INSERT INTO request VALUES(?,?,?,?)',(sid,request_id,fp,json.dumps(out))); return out
    def history(self,owner):
        with self.connect() as c:
            return [{'family':r['family'],**json.loads(r['result'])} for r in c.execute('SELECT family,result FROM practice WHERE owner=? AND result IS NOT NULL ORDER BY rowid DESC LIMIT 100',(owner,))]
