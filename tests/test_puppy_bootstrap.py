"""Exercise the guest bootstrap with stub commands and an isolated fake filesystem."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "posix" and shutil.which("sh"), "POSIX shell required")
class PuppyBootstrapTests(unittest.TestCase):
    def run_bootstrap(self, mode, active_after=0):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p/"bin").mkdir()
            (p/"sys/class/net/eth0").mkdir(parents=True)
            (p/"opt/ef").mkdir(parents=True)
            (p/"opt/ef/firewall-mode").write_text(mode)
            # Relocate absolute guest paths into the isolated fixture.
            script = (ROOT/"examples/puppy-start-ssh.sh").read_text()
            script = script.replace("/usr/sbin/sshd", "sshd")
            for path in ("/sys/class/net", "/opt/ef", "/run/sshd", "/run/sshd.pid",
                         "/var/log", "/etc/ssh"):
                script = script.replace(path, str(p)+path)
            (p/"bootstrap").write_text(script)
            stub = """#!/bin/sh
echo "$(basename "$0") $*" >> "$TEST_ROOT/calls"
case "$(basename "$0")" in
  sleep) exit 0 ;;
  ip) [ "$1" = "-4" ] && echo 'inet 10.0.2.15/24'; exit 0 ;;
  iptables)
    case "$1" in
      -S) echo "-P INPUT $TEST_POLICY"; [ "$ACTIVE_AFTER" = 0 ] && echo '-A INPUT -p tcp -j tcp_inbound' ;;
      -C) [ -f "$TEST_ROOT/rule" ] ;;
      -I) touch "$TEST_ROOT/rule" ;;
    esac ;;
  netstat) echo 'tcp 0 0 0.0.0.0:22 0.0.0.0:* LISTEN' ;;
esac
"""
            for name in ("modprobe","ip","udhcpc","sleep","iptables","sshd","netstat"):
                f=p/"bin"/name
                f.write_text(stub)
                f.chmod(0o755)
            env={**os.environ,"PATH":str(p/"bin")+":"+os.environ["PATH"],
                 "TEST_ROOT":tmp,"ACTIVE_AFTER":str(active_after), "TEST_POLICY":"ACCEPT" if mode == "none" else "DROP"}
            result=subprocess.run(["sh",str(p/"bootstrap")],env=env,capture_output=True,text=True,timeout=10)
            return result, (p/"calls").read_text()

    def test_puppy_scoped_rule_and_key_only_config(self):
        result,calls=self.run_bootstrap("puppy")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("iptables -I INPUT 1 -i eth0 -s 10.0.2.2/32 -p tcp --dport 22 -j ACCEPT",calls)
        self.assertIn("sshd -t -f",calls)
        self.assertIn("/usr/sbin/sshd -t -f", (ROOT/"examples/puppy-start-ssh.sh").read_text())
        self.assertIn("sshd -E",calls)
        config=(ROOT/"examples/prepare-puppy.sh").read_text()
        self.assertIn("PasswordAuthentication no",config)
        self.assertIn("KbdInteractiveAuthentication no",config)

    def test_missing_firewall_jump_does_not_start_sshd(self):
        result,calls=self.run_bootstrap("puppy",1)
        self.assertNotEqual(result.returncode,0)
        self.assertNotIn("sshd -E",calls)
        self.assertIn("firewall not initialized",result.stderr)

    def test_explicit_firewall_free_profile(self):
        result,calls=self.run_bootstrap("none")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("iptables -S INPUT",calls)
        self.assertIn("sshd -E",calls)

    def test_unknown_profile_fails_closed(self):
        result,calls=self.run_bootstrap("unknown")
        self.assertNotEqual(result.returncode,0)
        self.assertNotIn("sshd -f",calls)

    def test_preparation_preserves_wrapper_policy_and_root_ownership(self):
        recipe = (ROOT/"examples/prepare-puppy.sh").read_text()
        self.assertIn("etc/hosts.allow", recipe)
        self.assertIn("sshd: 10.0.2.2", recipe)
        self.assertNotIn("hosts.deny >", recipe)
        self.assertIn("set_inode_field", recipe)
        self.assertIn("stat /upper/root/.ssh/authorized_keys", recipe)
