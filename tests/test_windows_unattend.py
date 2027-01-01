import unittest
from xml.etree import ElementTree

from provisioning.windows_unattend import render_oobe


class WindowsUnattendTests(unittest.TestCase):
    def test_escapes_values_and_scopes_to_oobe(self):
        xml = render_oobe("test<&password", "reviewed.exe & argument")
        root = ElementTree.fromstring(xml)
        ns = {"u": "urn:schemas-microsoft-com:unattend"}
        self.assertEqual(root.find("u:settings", ns).attrib["pass"], "oobeSystem")
        self.assertEqual(root.find(".//u:CommandLine", ns).text, "reviewed.exe & argument")
        self.assertEqual(root.find(".//u:AdministratorPassword/u:Value", ns).text, "test<&password")
        self.assertEqual(root.find(".//u:LogonCount", ns).text, "1")

    def test_requires_explicit_inputs(self):
        with self.assertRaises(ValueError):
            render_oobe("", "reviewed.exe")
        with self.assertRaises(ValueError):
            render_oobe("test", "")
