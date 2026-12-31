import unittest
from app.services.static_judge import StaticJudge
from app.services.compiler_diagnostics import attach_practice_diagnostics, execution_category


class CFamilyTest(unittest.TestCase):
    def test_real_c_and_cpp_structure(self):
        for lang in ("c", "cpp"):
            with self.subTest(lang=lang):
                source = '// while(x) { }\nint main(){\nint a[3];\nfor(int i=0;i<=3;i++){a[i]=0;}\n}'
                result = StaticJudge().analyze(source, lang)
                self.assertTrue(result["ast_valid"], result)
                self.assertFalse(result["patterns"]["has_while_loop"])
                self.assertEqual(result["loops"], [{"type": "for", "lineno": 4}])
                self.assertTrue(any(n["kind"]=="subscript_expression" and n["lineno"]==4 for n in result["ast_nodes"]))
                self.assertTrue(any(n.get("operator")=="<=" for n in result["ast_nodes"]))

    def test_cpp_range_loop(self):
        result = StaticJudge().analyze("int main(){int a[]={1,2};for(auto v:a){}}", "cpp")
        self.assertTrue(result["ast_valid"], result)
        self.assertTrue(result["patterns"]["has_for_loop"])

    def test_parse_error_and_budget(self):
        for lang in ("c", "cpp"):
            j = StaticJudge()
            self.assertFalse(j.analyze("int main( {", lang)["ast_valid"])
            j.MAX_AST_NODES = 3
            self.assertFalse(j.analyze("int main() { return 0; }", lang)["ast_valid"])


class PracticeEvidenceTest(unittest.IsolatedAsyncioTestCase):
    async def test_real_syntax_prioritizes_probes_not_mastery(self):
        result = await attach_practice_diagnostics(
            {"success":False,"exit_code":1,"stderr":"untrusted diagnostic text"},
            "int main(){ int a[3]; return a[3]; }", "c")
        d = result["diagnostics"]
        self.assertEqual(d["category"], "runtime_failure")
        self.assertTrue(d["syntax_tree_valid"])
        self.assertEqual({p["status"] for p in d["hypotheses"]}, {"unconfirmed"})
        self.assertFalse(d["mastery_eligible"])
        self.assertFalse(d["runtime_trace_supported"])

    async def test_transport_error_never_produces_misconception(self):
        result = await attach_practice_diagnostics(
            {"success":False,"error":"provider unavailable","compile_error":"conflicting"},
            "int main(){return 0;}", "cpp")
        self.assertEqual(result["diagnostics"]["next_action"], "retry_execution")
        self.assertEqual(result["diagnostics"]["hypotheses"], [])
        self.assertEqual(result["diagnostics"]["static_findings"], [])

    def test_no_inference_from_stdout(self):
        self.assertEqual(execution_category({"success":True,"exit_code":0,"stdout":"error at line 4"}), "success")
        self.assertEqual(execution_category({"success":False,"exit_code":None}), "execution_unavailable")

    async def test_queued_result_is_sent_to_the_job_owner(self):
        from unittest.mock import AsyncMock, patch
        from types import SimpleNamespace
        from app.services import code_execution_worker as worker_module
        from app.services.job_queue import Job
        worker = worker_module.CodeExecutionWorker.__new__(worker_module.CodeExecutionWorker)
        worker.engine = SimpleNamespace(execute_code=AsyncMock(return_value={"success":False, "exit_code":1}))
        worker.ws_manager = SimpleNamespace(send_personal=AsyncMock())
        job = Job(user_id="fixture-owner", payload={"code":"int main(){return 1;}", "language":"c"})
        with patch.object(worker_module.settings,"DOCKER_SANDBOX_ENABLED",False):
            response = await worker._handle_code_execution(job)
        self.assertEqual(response["diagnostics"]["category"], "runtime_failure")
        last = worker.ws_manager.send_personal.await_args
        self.assertEqual(last.args[0], "fixture-owner")
        self.assertEqual(last.args[1].payload["result"], response)

    async def test_python_index_evidence_is_structural_and_formative(self):
        result = await attach_practice_diagnostics(
            {"success": False, "exit_code": 1}, "secret_name = [1]\nprint(secret_name[2])", "python")
        d = result["diagnostics"]
        self.assertTrue(d["syntax_tree_valid"])
        self.assertTrue(any(n["kind"] == "Subscript" and n["lineno"] == 2 for n in d["static_findings"]))
        self.assertNotIn("secret_name", str(d))
        self.assertEqual({h["kind"] for h in d["hypotheses"]}, {"array_bounds", "index_initialization"})
        self.assertFalse(d["mastery_eligible"])

    async def test_malformed_provider_response_does_not_crash_or_diagnose(self):
        for response in (None, [], {"success": True, "outcome": []},
                         {"success": False, "exit_code": 0, "compile_error": "contradiction"}):
            result = await attach_practice_diagnostics(response, "print(1)", "python")
            self.assertEqual(result["diagnostics"]["hypotheses"], [])
            self.assertEqual(result["diagnostics"]["next_action"], "retry_execution")

    async def test_queued_link_uses_authenticated_job_owner_not_payload(self):
        from unittest.mock import AsyncMock, patch
        from types import SimpleNamespace
        from app.services import code_execution_worker as worker_module
        from app.services.job_queue import Job
        worker = worker_module.CodeExecutionWorker.__new__(worker_module.CodeExecutionWorker)
        worker.engine = SimpleNamespace(execute_code=AsyncMock(return_value={"success":False, "exit_code":1}))
        worker.ws_manager = SimpleNamespace(send_personal=AsyncMock())
        job = Job(user_id="actual-owner", payload={"code":"a=[1]\nprint(a[2])", "language":"python",
                   "user_id":"untrusted-owner", "repair_mission_id":"mission-id"})
        async def attach(response, owner, mission):
            self.assertEqual(owner, "actual-owner")
            self.assertEqual(mission, "mission-id")
            self.assertEqual(response["diagnostics"]["category"], "runtime_failure")
            return {**response, "repair":{"status":"not_matched"}}
        with patch.object(worker_module.settings,"DOCKER_SANDBOX_ENABLED",False), patch.object(
                worker_module, "attach_owned_repair", side_effect=attach) as link:
            response = await worker._handle_code_execution(job)
        link.assert_awaited_once()
        self.assertEqual(response["repair"]["status"], "not_matched")
        self.assertEqual(worker.ws_manager.send_personal.await_args.args[0], "actual-owner")

    async def test_syntax_error_location_is_from_parser_not_stderr(self):
        for language, source in (("python", "for i in:\n    pass"), ("c", "int main( {"), ("cpp", "int main( {")):
            result = await attach_practice_diagnostics(
                {"success": False, "exit_code": 1, "compile_error": "fake: line 999"}, source, language)
            diagnostic = result["diagnostics"]
            self.assertEqual(diagnostic["category"], "compilation_failure")
            self.assertEqual(diagnostic["syntax_capability"], "syntax_tree")
            self.assertFalse(diagnostic["syntax_tree_valid"])
            self.assertTrue(diagnostic["syntax_errors"])
            self.assertEqual(diagnostic["syntax_errors"][0]["lineno"], 1)
            self.assertEqual(diagnostic["hypotheses"], [])
