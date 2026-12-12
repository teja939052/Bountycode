import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from bountyops_runtime import listener_pid, check_response, audit


def response(name, data, status=200):
    return check_response(name,status,'application/json',json.dumps(data).encode())


class RuntimeTests(unittest.TestCase):
    def test_listener(self):
        self.assertEqual(listener_pid('LISTEN 0 2048 127.0.0.1:8000 0.0.0.0:* users:(("python",pid=123,fd=15))',8000),123)

    def test_bad_listener(self):
        for text in ('', 'LISTEN 0 2048 0.0.0.0:8000 0.0.0.0:* users:(("python",pid=123,fd=15))', 'LISTEN 0 2048 127.0.0.1:8000 0.0.0.0:* users:(("python",pid=123,fd=15),("python",pid=124,fd=15))'):
            with self.assertRaises(ValueError): listener_pid(text,8000)

    def test_ready(self):
        self.assertTrue(response('readiness',{'ready':True}))
        self.assertFalse(response('readiness',{'ready':1}))
        self.assertFalse(response('readiness',{'ready':True},503))

    def test_health(self):
        data={'status':'healthy','database':'connected','cache':{'status':'connected','stats':{'redis':{'connected':True}}},'circuit_breakers':{'ai':{'is_open':False},'compiler':{'is_open':False}},'metrics':{'scope':'process','persistent':False,'services':{},'failures':0}}
        self.assertTrue(response('health',data))
        data['circuit_breakers']['ai']['is_open']=True
        self.assertFalse(response('health',data))
        self.assertFalse(response('health',{}))

    def test_auth(self):
        data={'success':False,'error':{'code':401}}
        self.assertTrue(response('direct-auth',data,401))
        self.assertFalse(response('proxy-auth',data,500))
        self.assertFalse(response('proxy-auth',{},401))

    def test_index(self):
        self.assertTrue(check_response('frontend-index',200,'text/html',b'abc',b'abc'))
        self.assertFalse(check_response('frontend-index',200,'text/html',b'abc',b'def'))

    def test_stale_blocks_http(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); index=root/'frontend/dist/index.html'; index.parent.mkdir(parents=True);index.write_bytes(b'html')
            proc={'pid':1,'start_ticks':1,'started_epoch':1}
            inv={'backend/app/main.py':(10**18,5,1)}
            with patch('bountyops_runtime.process_identity',return_value=proc),patch('bountyops_runtime.inputs',return_value=inv),patch('bountyops_runtime.http_get') as http:
                report=audit(root)
            self.assertEqual(report['status'],'NOT_VERIFIED');http.assert_not_called()

    def test_complete_and_changed_process(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); index=root/'frontend/dist/index.html'; index.parent.mkdir(parents=True);index.write_bytes(b'html')
            proc={'pid':1,'start_ticks':1,'started_epoch':100}
            for changed in (False,True):
                with patch('bountyops_runtime.process_identity',side_effect=[proc,proc,{**proc,'pid':2} if changed else proc,proc]),patch('bountyops_runtime.inputs',return_value={'source':(1,1,1)}),patch('bountyops_runtime.http_get',return_value=(200,'text/html',b'html')),patch('bountyops_runtime.check_response',return_value=True):
                    report=audit(root)
                self.assertEqual(report['status'],'NOT_VERIFIED' if changed else 'PASS')
                self.assertEqual(len(report['checks']),5)
