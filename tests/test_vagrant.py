import unittest, tempfile, json
from pathlib import Path
from providers.vagrant_local import LocalVagrant
from provisioning.blueprint import Guest

class VagrantTests(unittest.TestCase):
    def test_missing_box_never_deploys(self):
        with tempfile.TemporaryDirectory() as d:
            calls=[]
            def run(a,**kw):
                calls.append(a)
                class R: returncode=0; stdout=""
                return R()
            v=LocalVagrant(d,run); g=Guest("demo-guest","virtualbox","example/box")
            self.assertEqual(v.inspect(g)["state"],"absent")
            with self.assertRaises(ValueError): v.execute(g,"deploy",None,g.digest())
            self.assertFalse((Path(d)/g.name).exists())
            self.assertFalse(any("up" in c for c in calls))
    def test_existing_identity_and_reconcile(self):
        with tempfile.TemporaryDirectory() as d:
            g=Guest("demo-guest","virtualbox","example/box")
            p=Path(d)/g.name;p.mkdir()
            ident="11111111-1111-4111-8111-111111111111"
            idpath=p/".vagrant/machines/default/virtualbox/id";idpath.parent.mkdir(parents=True);idpath.write_text(ident)
            (p/".ef-identity.json").write_text(json.dumps(dict(uuid=ident,blueprint=g.digest())))
            def run(a,**kw):
                class R: returncode=0; stdout=""
                r=R()
                r.stdout=f'"demo-guest" {{{ident}}}' if a[1]=="list" else (f'UUID="{ident}"\nname="demo-guest"\nmemory={g.memory_mib}\n'
                    f'cpus={g.cpus}\nnic1="nat"\nForwarding(0)="ssh,tcp,127.0.0.1,{g.ssh_port},,22"\nVMState="running"')
                return r
            v=LocalVagrant(d,run)
            self.assertEqual(v.execute(g,"reconcile",ident,g.digest())["uuid"],ident)
            with self.assertRaises(ValueError): v.inspect(g,"22222222-2222-4222-8222-222222222222")
            with self.assertRaises(ValueError): v.execute(g,"standby",ident,"bad")