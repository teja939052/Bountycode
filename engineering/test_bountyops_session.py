import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch, AsyncMock
from urllib.parse import urlsplit, unquote
from contextlib import ExitStack
import bountyops_session as s


class SessionTests(unittest.TestCase):
    def test_environment(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY':'bad','SUPABASE_DB_URL':'remote','REDIS_URL':'remote'}):
            e=s.backend_env('a@:/?# %')
        self.assertNotIn('OPENAI_API_KEY',e)
        u=urlsplit(e['SUPABASE_DB_URL'])
        self.assertEqual((u.hostname,u.path,u.username,unquote(u.password)),('127.0.0.1','/bountycode_test','bountyops_test','a@:/?# %'))
        self.assertEqual(e['REDIS_URL'],'redis://127.0.0.1:6379/15')
    def test_occupied(self):
        with patch.object(s.subprocess,'run',return_value=Mock(stdout='LISTEN')):
            with self.assertRaises(s.SessionBlocked): s.require_free_ports()
    def test_free(self):
        with patch.object(s.subprocess,'run',return_value=Mock(stdout='')) as run:
            s.require_free_ports(); self.assertEqual(run.call_count,2)
    def test_ownership(self):
        with patch.object(s,'process_identity',return_value={'pid':99}):
            with self.assertRaises(s.SessionBlocked): s.require_owned(Path('/tmp'),{'backend':Mock(pid=42,poll=Mock(return_value=None))})
    def test_cleanup_real_child(self):
        with tempfile.TemporaryDirectory() as d:
            proc=s.launch([sys.executable,'-c','import time; time.sleep(60)'],Path(d),s.clean_env(),Path(d)/'log')
            s.stop_owned(proc)
            self.assertIsNotNone(proc.poll())
    def exercise(self, browser='PASS', second_failure=False, blocked=False, runtime_only=False, interrupt=False, student=None, learning=None, load=None, sustained=None):
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            root=Path(d); procs=[Mock(pid=1),Mock(pid=2)]; save=Mock()
            stack.enter_context(patch.object(s,'preflight',side_effect=s.SessionBlocked('blocked') if blocked else None,return_value='node'))
            stack.enter_context(patch.object(s.sys.stdin,'isatty',return_value=True))
            stack.enter_context(patch.object(s.getpass,'getpass',return_value='private'))
            stack.enter_context(patch.object(s,'live_columns',new=AsyncMock(return_value={})))
            stack.enter_context(patch.object(s,'require_free_ports'))
            launch=stack.enter_context(patch.object(s,'launch',side_effect=[procs[0],OSError()] if second_failure else procs))
            stack.enter_context(patch.object(s,'wait_runtime',side_effect=KeyboardInterrupt if interrupt else None,return_value={'status':'PASS'}))
            b=stack.enter_context(patch.object(s,'browser_audit',return_value={'status':browser}))
            stack.enter_context(patch.object(s,'require_owned'))
            stop=stack.enter_context(patch.object(s,'stop_owned'))
            cooldown=stack.enter_context(patch.object(s,'student_cooldown'))
            j=stack.enter_context(patch.object(s,'student_audit',return_value={'status':student}))
            learn=stack.enter_context(patch.object(s,'learning_audit',return_value={'status':learning}))
            load_probe=stack.enter_context(patch.object(s,'load_audit',return_value={'status':load}))
            sustain=stack.enter_context(patch.object(s,'sustained_audit',return_value={'status':sustained}))
            order=Mock()
            order.attach_mock(cooldown,'cooldown')
            order.attach_mock(j,'student')
            r=s.run(root,root/'out',save,not runtime_only,student is not None,learning is not None,load is not None,sustained is not None)
            if student is not None:
                cooldown.assert_called_once()
                j.assert_called_once()
                self.assertEqual([c[0] for c in order.mock_calls],['cooldown','student'])
                self.assertEqual(r['student_cooldown_seconds'],61)
                self.assertEqual(j.call_args.args[0],'private')
                self.assertTrue(any(c.args[0].name=='student.json' for c in save.call_args_list))
            else:
                j.assert_not_called()
                if learning is None and load is None and sustained is None: cooldown.assert_not_called()
            if learning is not None:
                learn.assert_called_once()
                self.assertEqual(learn.call_args.args[0],'private')
                self.assertTrue(any(c.args[0].name=='learning.json' for c in save.call_args_list))
            else:
                learn.assert_not_called()
            if load is not None:
                load_probe.assert_called_once()
                cooldown.assert_called_once_with(root, unittest.mock.ANY, 'load')
                self.assertTrue(any(c.args[0].name=='load.json' for c in save.call_args_list))
            else:
                load_probe.assert_not_called()
            if sustained is not None:
                sustain.assert_called_once()
                cooldown.assert_called_once_with(root, unittest.mock.ANY, 'sustained load')
                self.assertTrue(any(c.args[0].name=='sustained.json' for c in save.call_args_list))
            else:
                sustain.assert_not_called()
            self.assertNotIn('private',str(r).replace('Private raw',''))
            return r,launch.call_count,b.call_count,[c.args[0].pid for c in stop.call_args_list]
    def test_full_session(self):
        r,l,b,stop=self.exercise();self.assertEqual((r['status'],l,b,stop),('PASS',2,1,[2,1]))
    def test_browser_failure(self):
        r,l,b,stop=self.exercise(browser='NOT_VERIFIED');self.assertEqual((r['status'],stop),('NOT_VERIFIED',[2,1]))
    def test_partial_launch(self):
        r,l,b,stop=self.exercise(second_failure=True);self.assertEqual((r['status'],b,stop),('NOT_VERIFIED',0,[1]))
    def test_preflight_block(self):
        r,l,b,stop=self.exercise(blocked=True);self.assertEqual((r['status'],l,stop),('NOT_VERIFIED',0,[]))
    def test_runtime_only(self):
        r,l,b,stop=self.exercise(runtime_only=True);self.assertEqual((r['status'],b,stop),('PASS',0,[2,1]));self.assertFalse(r['browser_requested'])
    def test_interrupt(self):
        r,l,b,stop=self.exercise(interrupt=True);self.assertEqual((r['status'],stop),('INTERRUPTED',[2,1]))

    def test_student_success(self):
        r,l,b,stop=self.exercise(student='PASS');self.assertEqual((r['status'],stop),('PASS',[2,1]));self.assertTrue(r['student_requested'])
    def test_student_failure_cleanup(self):
        r,l,b,stop=self.exercise(student='NOT_VERIFIED');self.assertEqual((r['status'],stop),('NOT_VERIFIED',[2,1]))

    def test_cooldown_preserves_ownership(self):
        with patch.object(s,'require_owned') as owned, patch.object(s.time,'sleep') as sleep:
            order=Mock(); order.attach_mock(owned,'owned'); order.attach_mock(sleep,'sleep')
            s.student_cooldown(Path('/tmp'),{})
            self.assertEqual([c[0] for c in order.mock_calls],['owned','sleep','owned'])
            sleep.assert_called_once_with(61)

    def test_cooldown_blocks_lost_owner(self):
        with patch.object(s,'require_owned',side_effect=[None,s.SessionBlocked('lost owner')]), patch.object(s.time,'sleep'):
            with self.assertRaises(s.SessionBlocked): s.student_cooldown(Path('/tmp'),{})

    def test_cooldown_not_entered_without_owner(self):
        with patch.object(s,'require_owned',side_effect=s.SessionBlocked('lost owner')), patch.object(s.time,'sleep') as sleep:
            with self.assertRaises(s.SessionBlocked): s.student_cooldown(Path('/tmp'),{})
            sleep.assert_not_called()

    def test_learning_success(self):
        r,l,b,stop=self.exercise(learning='PASS');self.assertEqual((r['status'],stop),('PASS',[2,1]));self.assertTrue(r['learning_requested'])
    def test_learning_failure_cleanup(self):
        r,l,b,stop=self.exercise(learning='NOT_VERIFIED');self.assertEqual((r['status'],stop),('NOT_VERIFIED',[2,1]))

    def test_load_success(self):
        r,l,b,stop=self.exercise(load='PASS',runtime_only=True);self.assertEqual((r['status'],b,stop),('PASS',0,[2,1]));self.assertTrue(r['load_requested'])
    def test_load_failure_cleanup(self):
        r,l,b,stop=self.exercise(load='NOT_VERIFIED');self.assertEqual((r['status'],stop),('NOT_VERIFIED',[2,1]))

    def test_sustained_success(self):
        r,l,b,stop=self.exercise(sustained='PASS',runtime_only=True);self.assertEqual((r['status'],b,stop),('PASS',0,[2,1]));self.assertTrue(r['sustained_requested'])
    def test_sustained_failure_cleanup(self):
        r,l,b,stop=self.exercise(sustained='NOT_VERIFIED');self.assertEqual((r['status'],stop),('NOT_VERIFIED',[2,1]))
