import unittest
from providers.windows_wsl import allowed, windows_path
from provisioning.blueprint import Guest

class WindowsBridgeTests(unittest.TestCase):
    def test_only_provider_commands(self):
        uid="11111111-1111-4111-8111-111111111111"
        self.assertTrue(allowed(["VBoxManage","showvminfo",uid,"--machinereadable"]))
        self.assertTrue(allowed(["VBoxManage","startvm",uid,"--type=headless"]))
        self.assertFalse(allowed(["VBoxManage","unregistervm",uid,"--delete"]))
        self.assertFalse(allowed(["vagrant","destroy","-f"]))
        self.assertFalse(allowed(["powershell","-Command","id"]))
        self.assertFalse(allowed(["VBoxManage","startvm","demo","--type=gui"]))

    def test_pinned_version_and_port(self):
        with self.assertRaises(ValueError):
            Guest("demo","virtualbox","example/box",box_version="latest")
        with self.assertRaises(ValueError):
            Guest("demo","virtualbox","example/box",ssh_port=22)

if __name__=="__main__": unittest.main()
