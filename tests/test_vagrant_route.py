import json
import re
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import create_app, TOKEN

class VagrantRouteTests(unittest.TestCase):
    def test_review_is_required_and_one_use(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            cfg=root/"provider.json"
            cfg.write_text(json.dumps({"root":d,"guests":{"demo-guest":{"provider":"virtualbox","box":"example/box"}}}))
            with patch.dict("os.environ",{"ENDERFLEET_VAGRANT_CONFIG":str(cfg)}):
                app=create_app(root/"salt",root/"auth")
                c=app.test_client(); base="http://127.0.0.1:8765"
                self.assertEqual(c.post("/api/vagrant",base_url=base,json={}).status_code,401)
                with c.session_transaction(base_url=base) as s:
                    s["user"]=True;s["role_session"]="test-session"
                headers={"Origin":base,"X-Fleet-Token":TOKEN}
                self.assertEqual(c.post("/api/vagrant",base_url=base,json={}).status_code,403)
                with patch("vagrant_view.LocalVagrant") as provider:
                    p=provider.return_value
                    p.inspect.return_value={"verified":True,"identity_verified":True,"state":"running","uuid":"11111111-1111-4111-8111-111111111111"}
                    p.execute.return_value={"state":"stopped"}
                    def post(data): return c.post("/api/vagrant",base_url=base,headers=headers,json=data)
                    preview=post({"target":"demo-guest","action":"preview","operation":"standby"})
                    self.assertEqual(preview.status_code,200)
                    approval=preview.json["approval"]
                    data=dict(target="demo-guest",action="execute",operation="standby",approval=approval,confirm="demo-guest")
                    self.assertEqual(post(data).status_code,200)
                    self.assertEqual(post(data).status_code,403)
                    self.assertEqual(p.execute.call_count,1)
    def test_unknown_target_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with patch.dict("os.environ",{"ENDERFLEET_VAGRANT_CONFIG":""}):
                c=create_app(root,root/"auth").test_client(); base="http://127.0.0.1:8765"
                with c.session_transaction(base_url=base) as s:s["user"]=True;s["role_session"]="test"
                r=c.post("/api/vagrant",base_url=base,headers={"Origin":base,"X-Fleet-Token":TOKEN},
                         json={"target":"other","action":"preview","operation":"deploy"})
                self.assertEqual(r.status_code,403)