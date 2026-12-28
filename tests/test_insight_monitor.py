import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from app import create_app, TOKEN
from state_insight import compare,draft,effective_policy,next_check
from monitoring import Monitor,beacon_event
from policy_workflow import evaluate,simulate

class InsightTests(unittest.TestCase):
    def test_comparison_does_not_claim_unmanaged_ownership(self):
        r=compare([{"state":"pkg","fun":"installed","name":"nginx","__id__":"web","__sls__":"web"}],
                  {"nginx":"1","other":"2"},["nginx"])
        self.assertEqual(r["observed_unmanaged_packages"],["other"])
        self.assertEqual(r["observed_unmanaged_services"],["nginx"])
        self.assertIn("ownership",r["note"].lower())
    def test_drafts_and_input(self):
        self.assertIn("pkg:",draft("nginx","nginx",True,True,True)["sls"])
        with self.assertRaises(ValueError): draft("bad;cmd","nginx",True,True,True)
    def test_intervals_backoff_standby(self):
        p=effective_policy({"service":400},{"service":300},{"service":60})
        self.assertEqual(p["service"],60)
        self.assertEqual(next_check(100,"service",p,2),340)
        self.assertIsNone(next_check(100,"service",p,standby=True))
        with self.assertRaises(ValueError): effective_policy({"drift":1})
    def test_beacons_are_observations(self):
        self.assertIsNone(beacon_event("salt/beacon/other/service",{},{"a"}))
        self.assertEqual(beacon_event("salt/beacon/a/service",{},{"a"})["remediation"],"notify")
    def test_monitor_bounded_and_no_standby(self):
        m=Monitor(query=lambda *a:{"ok":True},workers=2)
        try:
            m.tick("config",[{"id":"a","transport":"salt-ssh"},{"id":"b","transport":"salt-minion"}],standby={"b"})
            m.close()
            self.assertTrue(all(r["target"]=="a" for r in m.snapshot()))
            self.assertLessEqual(len(m.snapshot()),1)
        finally: m.close()
    def test_policy_requires_exact_scope(self):
        rule=dict(mode="automatic",approval="review",expires=1000,targets=["a"],states=["web"],max_attempts=2)
        p=dict(revision="r1",fleet={"mode":"notify"},devices={"a":rule})
        self.assertTrue(evaluate(p,"a","web",now=10)["allowed"])
        p["states"]={"a":{"web":{"mode":"notify"}}}
        self.assertFalse(evaluate(p,"a","web",now=10)["allowed"])
        self.assertFalse(evaluate(p,"a","web",operation="dr",now=10)["allowed"])
        self.assertFalse(evaluate(p,"a","web",now=1001)["allowed"])
    def test_routes_auth_csrf_and_draft(self):
        with tempfile.TemporaryDirectory() as d:
            app=create_app(Path(d)/"salt",Path(d)/"auth")
            c=app.test_client(); base="http://127.0.0.1:8765"
            self.assertEqual(c.get("/state-insight",base_url=base).status_code,302)
            self.assertEqual(c.post("/api/design-new",base_url=base,json={}).status_code,401)
            c.get("/auth",base_url=base)
            with c.session_transaction(base_url=base) as s: csrf=s["csrf"]
            c.post("/auth",base_url=base,headers={"Origin":base},data={"csrf":csrf,"password":"synthetic-test-password"})
            h={"Origin":base,"X-Fleet-Token":TOKEN}
            for url in ("/state-insight","/monitoring","/design-new"):
                self.assertEqual(c.get(url,base_url=base).status_code,200)
            self.assertEqual(c.post("/api/monitoring",base_url=base,json={"action":"status"}).status_code,403)
            r=c.post("/api/design-new",base_url=base,headers=h,json=dict(name="web-a",role="web",cpus=1,memory_mib=1024,dependencies=[]))
            self.assertEqual(r.status_code,200)
            self.assertIn("nginx",r.json["sls"])

