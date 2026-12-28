import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from providers.scoped import ScopedProvider
from app import create_app, TOKEN

UID="11111111-1111-4111-8111-111111111111"
CID="a"*64

class ScopedTests(unittest.TestCase):
    def test_libvirt_identity_and_commands(self):
        calls=[]
        state=["shut off"]
        def run(args,**kwargs):
            calls.append(args)
            op=args[3]
            if op=="start": state[0]="running"
            if op=="shutdown": state[0]="shut off"
            return SimpleNamespace(returncode=0,stdout={"domname":"demo-vm","domuuid":UID,
                "domstate":state[0]}.get(op,""))
        p=ScopedProvider("libvirt","demo-vm",UID,run)
        start=p.inspect()
        self.assertEqual(p.execute("start",start)["state"],"running")
        current=p.inspect()
        self.assertEqual(p.execute("reconcile",current),current)
        self.assertEqual(p.execute("standby",current)["state"],"stopped")
        self.assertTrue(all(x[:3]==["virsh","--connect","qemu:///session"] for x in calls))
        with self.assertRaises(ValueError): p.execute("start",current)
    def test_docker_label_and_identity(self):
        data={"Id":CID,"Name":"/demo-job","Config":{"Labels":{"org.enderfleet.lab":"false"}},
              "State":{"Status":"running"}}
        def run(args,**kw):
            return SimpleNamespace(returncode=0,stdout=json.dumps([data]))
        p=ScopedProvider("docker","demo-job",CID,run)
        with self.assertRaises(ValueError): p.inspect()
        data["Config"]["Labels"]["org.enderfleet.lab"]="true"
        self.assertEqual(p.inspect()["state"],"running")
        with self.assertRaises(ValueError): ScopedProvider("docker","demo-job","short")
    def test_route_binding_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); cfg=root/"providers.json"
            cfg.write_text(json.dumps({"demo-job":{"kind":"docker","name":"demo-job","identity":CID}}))
            with patch.dict("os.environ",{"ENDERFLEET_SCOPED_PROVIDERS":str(cfg)}):
                app=create_app(root/"salt",root/"auth"); c=app.test_client()
                base="http://127.0.0.1:8765"; h={"Origin":base,"X-Fleet-Token":TOKEN}
                def post(data,headers=h): return c.post("/api/scoped-providers",base_url=base,headers=headers,json=data)
                self.assertEqual(post({}).status_code,401)
                with c.session_transaction(base_url=base) as s:s["user"]=True;s["role_session"]="session-a"
                self.assertEqual(post({},{"Origin":"http://example.invalid"}).status_code,403)
                observed={"provider":"docker","name":"demo-job","identity":CID,"state":"running"}
                with patch("scoped_view.ScopedProvider.inspect",return_value=observed), patch("scoped_view.ScopedProvider.execute",return_value={"state":"stopped"}) as execute:
                    preview=post({"target":"demo-job","action":"preview","operation":"standby"})
                    token=preview.json["approval"]
                    data=dict(target="demo-job",action="execute",operation="standby",approval=token,confirm="demo-job")
                    with c.session_transaction(base_url=base) as s:s["role_session"]="session-b"
                    self.assertEqual(post(data).status_code,403)
                    with c.session_transaction(base_url=base) as s:s["role_session"]="session-a"
                    self.assertEqual(post(data).status_code,403)
                    execute.assert_not_called()
                    token=post({"target":"demo-job","action":"preview","operation":"standby"}).json["approval"]
                    data["approval"]=token
                    self.assertEqual(post(data).status_code,200)
                    self.assertEqual(post(data).status_code,403)
                    execute.assert_called_once()
