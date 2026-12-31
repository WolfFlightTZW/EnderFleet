import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from app import create_app
from inventory_audit import observe, summarize, result_value
from salt_transport import ssh_options

class InventoryAuditTests(unittest.TestCase):
    @patch.dict(os.environ,{"ENDERFLEET_AUDIT_TCP_PORTS":"8080"})
    def test_summarize(self):
        facts={"grains.item":{"value":{"os":"Ubuntu","secret":"omit"}},
               "pkg.list_pkgs":{"value":{"nginx":"1","postgresql":"16"}},
               "service.get_running":{"value":["nginx.service"]},
               "network.netstat":{"value":[{"proto":"tcp","state":"LISTEN","local-address":"127.0.0.1:8080","program":"omit"}]}}
        r=summarize("node","salt-ssh",facts,"now")
        self.assertEqual(r["listening_tcp_ports"],[8080])
        self.assertNotIn("secret",r["grains"])
        self.assertEqual([s["confidence"] for s in r["suggestions"]],["medium","low"])
        self.assertFalse(r["suggestions"][1]["running_workload_verified"])
        self.assertFalse(r["suggestions"][0]["ownership_verified"])
        self.assertEqual(r["policy"],"Observations only; no state applied")
    def test_unknown_and_failed(self):
        r=summarize("node","salt-minion",{"grains.item":{"error":"unavailable"}},"now")
        self.assertEqual(r["grains"],{})
        self.assertIn("grains.item",r["errors"])
        with self.assertRaises(ValueError): result_value('{"node":{"retcode":255,"parsed":null}}',"node")
        self.assertEqual(result_value('{"node":{"retcode":0,"parsed":{"os":"Ubuntu"}}}',"node")["os"],"Ubuntu")
    def test_no_dispatch_unknown_or_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/"master").write_text("publish_port: 4505\npki_dir: "+tmp)
            (p/"roster").write_text("node: {host: example.invalid}")
            (p/"minions").mkdir(); (p/"minions/node").write_text("fixture")
            def fail(*a,**kw): self.fail("unexpected dispatch")
            with self.assertRaises(ValueError): observe(p,"node","salt-ssh",fail)
            with self.assertRaises(ValueError): observe(p,"other","salt-minion",fail)
    def test_route_auth_csrf_and_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/"master").write_text("publish_port: 4505\npki_dir: "+tmp)
            (p/"roster").write_text("node: {host: example.invalid}"); (p/"minions").mkdir()
            c=create_app(p,p/"auth").test_client(); base="http://127.0.0.1:8765"
            self.assertEqual(c.post("/api/discover-existing",base_url=base,json={}).status_code,401)
            import re, secrets
            form=c.get("/auth",base_url=base)
            csrf=re.search(rb'name="csrf" value="([^"]+)',form.data)[1].decode()
            c.post("/auth",base_url=base,headers={"Origin":base},data={"csrf":csrf,"password":secrets.token_urlsafe(24)})
            page=c.get("/discover-existing",base_url=base)
            self.assertEqual(page.status_code,200)
            self.assertEqual(c.post("/api/discover-existing",base_url=base,json={}).status_code,403)
            import app
            token=app.TOKEN
            headers={"Origin":base,"X-Fleet-Token":token}
            with patch("inventory_audit.observe",return_value={"target":"node"}) as query:
                self.assertEqual(c.post("/api/discover-existing",base_url=base,headers=headers,json={"target":"node","transport":"salt-ssh"}).status_code,200)
                query.assert_called_once()
            self.assertEqual(c.post("/api/discover-existing",base_url=base,headers=headers,json={"target":"node","transport":"salt-ssh","command":"bad"}).status_code,400)
    def test_known_hosts_invalid_fails_closed(self):
        with patch.dict(os.environ,{"ENDERFLEET_SSH_KNOWN_HOSTS":"relative"}):
            with self.assertRaises(ValueError): ssh_options()

if __name__=="__main__": unittest.main()
