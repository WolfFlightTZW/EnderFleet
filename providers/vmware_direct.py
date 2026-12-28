"""Opt-in VMware Workstation full clones from an operator-owned powered-off template."""
import json
from pathlib import Path
import re
import subprocess
import time
import uuid
from providers.scoped import identifier


def vmx_uuid(path):
    text = path.read_text(encoding="utf-8")
    match = re.search(r'^uuid\.bios\s*=\s*"([0-9a-fA-F -]{32,47})"\s*$', text, re.M)
    if not match:
        raise ValueError("VMware BIOS identity unavailable")
    return uuid.UUID(hex=re.sub(r"[^0-9a-fA-F]", "", match.group(1))).hex


def pending_uuid(path):
    # Workstation can assign the clone BIOS UUID on first power-on.
    return bool(re.search(r'^uuid\.bios\s*=\s*""\s*$', path.read_text(encoding="utf-8"), re.M))


class VMwareDirect:
    def __init__(self, root, template, name, template_uuid, runner=subprocess.run):
        self.root = Path(root).resolve()
        self.template = Path(template).resolve()
        self.name = identifier(name)
        self.template_uuid = uuid.UUID(template_uuid).hex
        self.run = runner
        if not self.root.is_dir() or not self.template.is_file() or self.root in self.template.parents:
            raise ValueError("Separate existing lab root and template required")
        self.project = self.root / self.name
        if self.project.is_symlink() or self.project.resolve().parent != self.root:
            raise ValueError("Invalid project path")
        self.vmx = self.project / (self.name + ".vmx")

    def call(self, *args):
        p = self.run(["vmrun", "-T", "ws", *map(str,args)], stdin=subprocess.DEVNULL,
                     capture_output=True, text=True, timeout=300, check=False)
        if p.returncode or len(p.stdout)>2_000_000:
            raise ValueError("VMware outcome unverified; inspect before retry")
        return p.stdout.strip()

    def running(self):
        lines = self.call("list").splitlines()
        if not lines or not re.fullmatch(r"Total running VMs: [0-9]+", lines[0]):
            raise ValueError("Invalid VMware inventory")
        return {Path(p).resolve() for p in lines[1:] if p}

    def inspect(self):
        running = self.running()
        if not self.project.exists():
            return {"state": "absent"}
        marker = self.project / "identity.json"
        intent = self.project / "intent.json"
        if not marker.exists() and intent.is_file() and self.vmx.is_file() and not self.vmx.is_symlink():
            r = json.loads(intent.read_text())
            if (r == {"name":self.name,"template":str(self.template),"template_uuid":self.template_uuid}
                    and pending_uuid(self.vmx) and self.vmx not in running):
                return {"state":"pending-first-start"}
            raise ValueError("Partial clone identity requires review")
        if not marker.is_file() or not self.vmx.is_file() or self.vmx.is_symlink():
            raise ValueError("Partial project requires review")
        r = json.loads(marker.read_text())
        if (r.get("template_uuid") != self.template_uuid or r.get("template") != str(self.template)
                or r.get("name") != self.name or not re.fullmatch(r"[0-9a-f]{32}", r.get("uuid",""))
                or vmx_uuid(self.vmx) != r["uuid"] or r["uuid"] == self.template_uuid):
            raise ValueError("VMware identity mismatch")
        return {"state": "running" if self.vmx in running else "stopped", "uuid": r["uuid"]}

    def execute(self, operation, reviewed):
        observed = self.inspect()
        if observed != reviewed:
            raise ValueError("Observation changed")
        if operation == "deploy" and observed["state"] == "absent":
            if vmx_uuid(self.template) != self.template_uuid or self.template in self.running():
                raise ValueError("Template identity or power state changed")
            self.project.mkdir(mode=0o700)
            # Keep intent and partial output on failure for operator review.
            (self.project / "intent.json").write_text(json.dumps({"name": self.name,
                "template": str(self.template), "template_uuid": self.template_uuid}))
            self.call("clone", self.template, self.vmx, "full", "-cloneName=" + self.name)
            if pending_uuid(self.vmx):
                return self.inspect()
            ident = vmx_uuid(self.vmx)
            if ident == self.template_uuid:
                raise ValueError("Clone identity not distinct")
            (self.project / "identity.json").write_text(json.dumps({"name": self.name,
                "template": str(self.template), "template_uuid": self.template_uuid, "uuid": ident}))
            return self.inspect()
        if operation == "reconcile" and observed["state"] in ("running","stopped"):
            return observed
        if operation == "start" and observed["state"] == "pending-first-start":
            self.call("start", self.vmx, "nogui")
            ident = vmx_uuid(self.vmx)
            if ident == self.template_uuid or self.vmx not in self.running():
                raise ValueError("First boot identity requires review")
            (self.project / "identity.json").write_text(json.dumps({"name": self.name,
                "template": str(self.template), "template_uuid": self.template_uuid, "uuid": ident}))
            return self.inspect()
        if operation == "start" and observed["state"] == "stopped":
            self.call("start", self.vmx, "nogui")
            wanted = "running"
        elif operation == "standby" and observed["state"] == "running":
            self.call("stop", self.vmx, "soft")
            wanted = "stopped"
        else:
            raise ValueError("Operation does not match observed state")
        for _ in range(60):
            after = self.inspect()
            if after["state"] == wanted:
                return after
            time.sleep(1)
        raise ValueError("Outcome unverified; inspect before retry")
