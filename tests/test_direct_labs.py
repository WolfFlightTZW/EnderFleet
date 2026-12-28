import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from app import create_app, TOKEN
from providers.vmware_direct import VMwareDirect, vmx_uuid

UID = "11111111111141118111111111111111"
NEW = "22222222222242228222222222222222"


def vmx(path, ident):
    path.write_text('uuid.bios = "' + ident + '"\n')


class VMwareTests(unittest.TestCase):
    def test_full_clone_identity_reconcile_and_standby(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); lab=root/"lab"; lab.mkdir()
            template=root/"source.vmx"; vmx(template, UID)
            running=set()
            calls=[]
            def run(args, **kw):
                calls.append(args)
                op=args[3]; out=""
                if op=="list":
                    out="Total running VMs: "+str(len(running))+"\n"+"\n".join(running)
                elif op=="clone": vmx(Path(args[5]),NEW)
                elif op=="start": running.add(args[4])
                elif op=="stop": running.remove(args[4])
                return SimpleNamespace(returncode=0,stdout=out)
            p=VMwareDirect(lab,template,"demo-guest",UID,run)
            self.assertEqual(p.inspect(),{"state":"absent"})
            result=p.execute("deploy",p.inspect())
            self.assertEqual(result["uuid"],NEW)
            result=p.execute("start",result)
            self.assertEqual(result["state"],"running")
            before=len(calls)
            self.assertEqual(p.execute("reconcile",result),result)
            self.assertTrue(all(c[3]=="list" for c in calls[before:]))
            stopped=p.execute("standby",result)
            self.assertEqual(stopped["uuid"],NEW)
            self.assertEqual(stopped["state"],"stopped")
            vmx(p.vmx,UID)
            with self.assertRaises(ValueError): p.inspect()

    def test_partial_and_changed_template_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); lab=root/"lab"; lab.mkdir()
            template=root/"source.vmx"; vmx(template,NEW)
            def run(args,**kw):
                return SimpleNamespace(returncode=0,stdout="Total running VMs: 0")
            p=VMwareDirect(lab,template,"demo-guest",UID,run)
            with self.assertRaises(ValueError): p.execute("deploy",p.inspect())
            self.assertFalse(p.project.exists())
            p.project.mkdir()
            with self.assertRaises(ValueError): p.inspect()


class DirectRouteTests(unittest.TestCase):
    def test_approval_bound_to_session_target_operation_and_config(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); cfg=root/"labs.json"
            cfg.write_text(json.dumps({"demo-guest":{"provider":"vmware"}}))
            with patch.dict("os.environ",{"ENDERFLEET_DIRECT_LABS":str(cfg)}), patch("direct_lab_view.VMwareDirect") as cls:
                cls.return_value.inspect.return_value={"state":"absent"}
                cls.return_value.execute.return_value={"state":"stopped","uuid":NEW}
                c=create_app(root/"salt",root/"auth").test_client()
                base="http://127.0.0.1:8765"
                headers={"Origin":base,"X-Fleet-Token":TOKEN}
                data={"target":"demo-guest","operation":"deploy","action":"preview"}
                self.assertEqual(c.post("/api/direct-labs",base_url=base,json=data).status_code,401)
                with c.session_transaction(base_url=base) as s:
                    s["user"]=True; s["role_session"]="test"
                self.assertEqual(c.post("/api/direct-labs",base_url=base,json=data).status_code,403)
                def post(body): return c.post("/api/direct-labs",base_url=base,headers=headers,json=body)
                approval=post(data).json["approval"]
                execute=dict(data,action="execute",approval=approval,confirm="demo-guest")
                self.assertEqual(post(execute).status_code,200)
                self.assertEqual(post(execute).status_code,403)
                self.assertEqual(cls.return_value.execute.call_count,1)
                approval=post(data).json["approval"]
                cfg.write_text(cfg.read_text()+" ")
                self.assertEqual(post(dict(execute,approval=approval)).status_code,409)
                self.assertEqual(post(dict(data,target="other")).status_code,403)


if __name__=="__main__":
    unittest.main()
