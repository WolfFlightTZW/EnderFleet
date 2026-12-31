import unittest,yaml
from beacon_policy import beacon_spec,beacon_state,event_record

class BeaconTests(unittest.TestCase):
    def test_spec_and_event_are_scoped(self):
        spec=beacon_spec(["cron","rsyslog"],60)
        self.assertTrue(spec["beacons"]["service"][-1]["disable_during_state_run"])
        state=yaml.safe_load(beacon_state(["cron"],60))
        self.assertIn("file.managed",state["ef-managed-service-beacons"])
        self.assertIn("Managed by Salt from beacon_policy:beacon_state",
                      str(state["ef-managed-service-beacons"]))
        self.assertIsNone(event_record("salt/beacon/other/service",{"fixture"},100))
        self.assertEqual(event_record("salt/beacon/fixture/service",{"fixture"},100)["action"],"notify")
        with self.assertRaises(ValueError): beacon_spec(["x;command"])
