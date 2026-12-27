import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import create_app
from discovery import discover, ping
from provisioning.topology import order
from provisioning.recovery import classify_recovery
from provisioning.fleet import reconcile

class AlphaTests(unittest.TestCase):
    def test_discovery_and_auth(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"master").write_text("publish_port: 4505\npki_dir: " + tmp)
            (root/"roster").write_text("demo-node: {host: example.invalid}")
            (root/"minions").mkdir()
            (root/"minions/demo-node").write_text("synthetic")
            self.assertEqual(discover(root)["duplicates"], ["demo-node"])
            app=create_app(root, root/"auth")
            c=app.test_client()
            base="http://127.0.0.1:8765"
            self.assertEqual(c.get("/api/discovery",base_url=base).status_code,401)
            page=c.get("/auth",base_url=base)
            import re
            csrf=re.search(rb'name="csrf" value="([^"]+)"',page.data)[1].decode()
            password="synthetic-test-password"
            response=c.post("/auth",base_url=base,headers={"Origin":base},
                            data={"csrf":csrf,"password":password})
            self.assertEqual(response.status_code,302)
            self.assertEqual(c.get("/api/discovery",base_url=base).status_code,200)
            self.assertEqual(c.post("/api/ping",base_url=base,json={"target":"demo-node","transport":"salt-ssh"}).status_code,403)
            self.assertNotIn(password,(root/"auth/admin-hash").read_text())
    def test_missing_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(discover(tmp)["master"])
            with self.assertRaises(ValueError):
                ping(tmp,"unknown","salt-ssh")
    def test_lifecycle(self):
        self.assertEqual(classify_recovery({"lifecycle":"standby"},{"state":"absent"}),"standby")
        self.assertEqual(classify_recovery({"lifecycle":"running"},{"state":"absent"},"old"),"lost")
    def test_inventory_merge(self):
        rows=reconcile([{"id":"demo","transport":"salt-ssh"},{"id":"demo","transport":"salt-minion"}],{})
        self.assertEqual(len(rows),1)
        self.assertEqual(len(rows[0]["transports"]),2)
    def test_topology(self):
        a=dict(hostname="a",address="192.0.2.1",node_id=1,key_ref="ref-a")
        b=dict(hostname="b",address="192.0.2.2",node_id=2,key_ref="ref-b",depends_on=["a"])
        self.assertEqual(order({"b":b,"a":a}),["a","b"])
        a["depends_on"]=["b"]
        with self.assertRaises(ValueError): order({"a":a,"b":b})
