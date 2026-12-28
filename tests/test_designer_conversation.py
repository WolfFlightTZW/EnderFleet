import tempfile
from pathlib import Path
import unittest
from app import create_app, TOKEN
from provisioning.designer import discuss


class DesignerTests(unittest.TestCase):
    def test_questions_and_bounded_draft(self):
        goal="Provide a new web service for the lab"
        first=discuss(goal)
        self.assertEqual(len(first["questions"]),2)
        self.assertIn("web",first["tentative_roles"])
        decisions=dict(name="web-demo",role="web",placement="qemu",cpus=1,memory_mib=1024)
        draft=discuss(goal,decisions=decisions)
        self.assertEqual(draft["status"],"draft")
        self.assertIn("nginx",draft["sls"])
        self.assertFalse(draft["deployment_authorized"])
        self.assertEqual(draft["validation"]["capacity"],"unverified")
        with self.assertRaises(ValueError):
            discuss(goal,decisions=dict(decisions,cpus=100))
        with self.assertRaises(ValueError):
            discuss(goal,decisions=dict(decisions,dependencies=["web-demo"]))

    def test_authenticated_route(self):
        with tempfile.TemporaryDirectory() as d:
            c=create_app(Path(d)/"salt",Path(d)/"auth").test_client()
            base="http://127.0.0.1:8765"
            body=dict(goal="Provide a web service",decisions={})
            self.assertEqual(c.post("/api/design-conversation",base_url=base,json=body).status_code,401)
            with c.session_transaction(base_url=base) as s: s["user"]=True;s["role_session"]="test"
            self.assertEqual(c.get("/design-conversation",base_url=base).status_code,200)
            self.assertEqual(c.post("/api/design-conversation",base_url=base,json=body).status_code,403)
            r=c.post("/api/design-conversation",base_url=base,
                     headers={"Origin":base,"X-Fleet-Token":TOKEN},json=body)
            self.assertEqual(r.status_code,200)
            self.assertEqual(len(r.json["questions"]),2)
