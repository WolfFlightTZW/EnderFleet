import unittest
from unittest.mock import patch, Mock
from remediation_evidence import summarize_return
from remediation_evidence import save_evidence, recent_evidence
from remediation_diagnostics import inspect_service, install
from remediation_lab import reconcile
from flask import Flask, abort


class DiagnosticsTests(unittest.TestCase):
    def test_result_classification(self):
        raw={"key":{"__id__":"service","result":False,"changes":{},"comment":"failed"}}
        r=summarize_return("a","service","r1",raw,jid="123")
        self.assertEqual((r["status"],r["states"][0]["result"]),("failed",False))
        self.assertNotIn("comment",r["states"][0])
        self.assertEqual(summarize_return("a","s","r",timed_out=True)["status"],"timeout")
        self.assertEqual(summarize_return("a","s","r",[])["status"],"unexpected-return")

    @patch("remediation_diagnostics.discover")
    @patch("remediation_diagnostics.subprocess.run")
    def test_native_and_ssh_exact_scope(self,run,discovery):
        for transport in ("salt-minion","salt-ssh"):
            discovery.return_value={"targets":[{"id":"fixture","transport":transport}]}
            run.return_value=Mock(returncode=0,stdout='{"fixture":true}')
            r=inspect_service("/fixture","fixture",transport,"example.service")
            self.assertTrue(r["status"]["value"])
            args=run.call_args_list[-1].args[0]
            self.assertIn("cmd.run_all",args)
            self.assertIn("python_shell=False",args)
            self.assertIn("-L",args)
            with self.assertRaises(ValueError):
                inspect_service("/fixture","other",transport,"example.service")
            with self.assertRaises(ValueError):
                inspect_service("/fixture","fixture",transport,"x;id")

    def test_csrf(self):
        app=Flask(__name__)
        install(app, "/fixture", lambda:abort(403), "token")
        self.assertEqual(app.test_client().post("/api/service-diagnostics",json={}).status_code,403)

    def test_history_keeps_failed_and_followup(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            save_evidence(root,dict(target="fixture",status="failed",jid="123"))
            save_evidence(root,dict(target="fixture",status="returned",jid="124"))
            save_evidence(root,dict(target="other",status="failed"))
            self.assertEqual([r["jid"] for r in recent_evidence(root,"fixture")],["123","124"])

    def test_unknown_apply_outcome_is_audited_without_retry(self):
        policy={"targets":{"a":{"s":dict(mode="active immediate",revision="r",
            approval="review",expires=1000,action="restart-service",attempts=3)}}}
        calls=[]; audit=[]
        def fail(*args):
            calls.append(1)
            raise TimeoutError()
        result=reconcile(policy,"a","s","r",lambda *a:dict(known=True,drift=True),
            lambda *a:dict(target="a",state="s",revision="r",safe=True,action="restart-service"),
            fail,lambda *a:False,audit.append,100)
        self.assertEqual(result["result"],"outcome-unverified")
        self.assertEqual(len(calls),1)
        self.assertEqual(audit,[result])
