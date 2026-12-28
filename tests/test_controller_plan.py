import unittest
from datetime import datetime, timezone
from provisioning.controller_plan import plan

class ControllerPlanTests(unittest.TestCase):
    def setUp(self):
        self.m=dict(revision="abc123",created_at="2026-01-01T00:00:00Z",
                    config_digest="a"*64,protected_backup_digest="b"*64,
                    secret_reference_count=2,identity_reference="replica",
                    isolated=True,connectivity_verified=True,client_verified=True,authorities=1)
        self.now=datetime(2026,1,1,1,tzinfo=timezone.utc)
    def test_review_only(self):
        p=plan(self.m,self.now)
        self.assertEqual(p["blockers"],[])
        self.assertFalse(p["execution_supported"])
    def test_split_authority_and_missing_proof(self):
        self.m.update(authorities=2,isolated=False,client_verified=False)
        self.assertEqual(len(plan(self.m,self.now)["blockers"]),3)
    def test_reject_secret_material_and_future_backup(self):
        self.m["password"]="unexpected"
        with self.assertRaises(ValueError): plan(self.m,self.now)
        del self.m["password"]
        self.m["created_at"]="2027-01-01T00:00:00Z"
        with self.assertRaises(ValueError): plan(self.m,self.now)
