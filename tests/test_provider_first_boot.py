import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from providers.vmware_direct import VMwareDirect

class FirstBootTests(unittest.TestCase):
    def test_pending_clone_gets_identity_only_after_start(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); lab=root/'lab'; lab.mkdir()
            template=root/'base.vmx'
            template.write_text('uuid.bios = "'+'1'*32+'"\n')
            running=set()
            def run(args, **kwargs):
                op=args[3]; out=''
                if op=='list':
                    out='Total running VMs: '+str(len(running))+'\n'+'\n'.join(running)
                elif op=='clone':
                    Path(args[5]).write_text('uuid.bios = ""\n')
                elif op=='start':
                    running.add(args[4])
                    Path(args[4]).write_text('uuid.bios = "'+'2'*32+'"\n')
                elif op=='stop': running.remove(args[4])
                return SimpleNamespace(returncode=0,stdout=out)
            provider=VMwareDirect(lab,template,'demo-guest','1'*32,run)
            result=provider.execute('deploy',provider.inspect())
            self.assertEqual(result['state'],'pending-first-start')
            self.assertFalse((provider.project/'identity.json').exists())
            result=provider.execute('start',result)
            self.assertEqual(result,dict(state='running',uuid='2'*32))
            self.assertEqual(provider.execute('reconcile',result),result)
            self.assertEqual(provider.execute('standby',result)['state'],'stopped')
            (provider.project/'identity.json').unlink()
            provider.vmx.write_text('uuid.bios = "'+'3'*32+'"\n')
            with self.assertRaises(ValueError): provider.inspect()
