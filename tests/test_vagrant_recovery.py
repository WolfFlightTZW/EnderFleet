import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from providers.vagrant_local import LocalVagrant
from provisioning.blueprint import Guest

UID="11111111-1111-4111-8111-111111111111"

class PartialTests(unittest.TestCase):
    def test_partial_recovery_requires_exact_template_and_identity(self):
        with tempfile.TemporaryDirectory() as d:
            g=Guest("demo-guest","virtualbox","example/box")
            p=Path(d)/g.name;p.mkdir()
            def run(args,**kw):
                if args[1]=="list": out=f'"{g.name}" {{{UID}}}'
                else: out=(f'UUID="{UID}"\nname="{g.name}"\nmemory={g.memory_mib}\n'
                           f'cpus={g.cpus}\nnic1="nat"\nForwarding(0)="ssh,tcp,127.0.0.1,{g.ssh_port},,22"\nVMState="poweroff"')
                return SimpleNamespace(returncode=0,stdout=out)
            provider=LocalVagrant(d,run)
            (p/"Vagrantfile").write_text(provider.template(g))
            i=p/".vagrant/machines/default/virtualbox/id";i.parent.mkdir(parents=True);i.write_text(UID)
            with self.assertRaises(ValueError): provider.inspect(g)
            (p/".ef-deploy-intent.json").write_text(json.dumps({"blueprint":g.digest(),"name":g.name}))
            self.assertEqual(provider.inspect(g)["state"],"partial")
            (p/"Vagrantfile").write_text("changed")
            with self.assertRaises(ValueError): provider.execute(g,"recover",None,g.digest())
            (p/".ef-deploy-intent.json").write_text(json.dumps({"blueprint":g.digest(),"name":g.name}))
            (p/"Vagrantfile").write_text(provider.template(g))
            self.assertEqual(provider.execute(g,"recover",None,g.digest())["uuid"],UID)
            self.assertTrue((p/".ef-identity.json").exists())
