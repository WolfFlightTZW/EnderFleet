import unittest
from provisioning.blueprint import Guest, plan

class BlueprintTests(unittest.TestCase):
    def test_bounds(self):
        for kwargs in ({"name":"../x"},{"cpus":0},{"memory_mib":99999},{"provider":"unknown"},{"box":"../escape"}):
            args=dict(name="demo-guest",provider="virtualbox",box="debian/bookworm64")
            args.update(kwargs)
            with self.assertRaises(ValueError): Guest(**args)
    def test_plans(self):
        g=Guest("demo-guest","virtualbox","debian/bookworm64")
        self.assertFalse(plan(g,{"state":"absent"})["allowed"])
        self.assertEqual(plan(g,{"verified":True,"state":"absent"})["action"],"deploy")
        self.assertFalse(plan(g,{"verified":True,"state":"absent","project_exists":True})["allowed"])
        self.assertFalse(plan(g,{"verified":True,"state":"running","uuid":"x"})["allowed"])
        for state,action in (("running","standby"),("stopped","start")):
            self.assertEqual(plan(g,dict(verified=True,state=state,uuid="x",identity_verified=True))["action"],action)