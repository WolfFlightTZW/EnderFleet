import tempfile
import unittest
from pathlib import Path
from container_plans import ContainerPlans
from providers.docker_lab import IMAGE,DockerLab

class ContainerPlanTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.spec=dict(site='lab',name='ef-test-owned',image='base',body='Hello')
        self.plans=ContainerPlans({'lab':dict(target='host',transport='salt-ssh',images={'base':IMAGE})},
            lambda *a:None,lambda:{'host':dict(transports={'salt-ssh':'cfg'})},self.tmp.name)
    def test_exact_plan_and_reject_untrusted_input(self):
        p=self.plans.compile(self.spec)
        self.assertEqual(p['network'],'none')
        self.assertFalse(p['execution_authorized'])
        for changes in ({'image':'unknown'},{'body':'$(id)'},{'name':'existing'}, {'site':'other'},
                        {'command':'anything'}):
            with self.assertRaises(ValueError):self.plans.compile(dict(self.spec,**changes))
    def test_unowned_names_rejected(self):
        with self.assertRaises(ValueError):DockerLab(self.tmp.name,name='system',image=IMAGE)
    def test_approval_is_single_use_and_owner_bound(self):
        self.plans.pending['token']=(float('inf'),'owner',self.plans.compile(self.spec))
        with self.assertRaises(ValueError):self.plans.apply('token','other','wrong')
        with self.assertRaises(ValueError):self.plans.apply('token','owner','wrong')
