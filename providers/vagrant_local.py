"""Local Vagrant lab controller. Only operator-configured projects are eligible."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import uuid
from provisioning.blueprint import Guest

class LocalVagrant:
    def __init__(self, root, run=subprocess.run):
        self.root=Path(root).expanduser().resolve()
        self.run=run

    def call(self, args, cwd=None):
        p=self.run(args,cwd=cwd,capture_output=True,text=True,timeout=300,
                   stdin=subprocess.DEVNULL,check=False)
        if p.returncode: raise ValueError("Provider command failed; inspect before retry")
        return p.stdout

    def project(self,g):
        p=self.root/g.name
        if p.is_symlink() or p.resolve().parent!=self.root: raise ValueError("Invalid project path")
        return p

    def inventory(self):
        raw=self.call(["VBoxManage","list","vms"])
        out={}
        for line in raw.splitlines():
            m=re.fullmatch(r'"([^"]+)" \{([0-9a-fA-F-]{36})\}',line.strip())
            if not m: raise ValueError("Unrecognized provider inventory")
            out[str(uuid.UUID(m[2]))]=m[1]
        return out

    def inspect(self,g,expected=None):
        p=self.project(g)
        inv=self.inventory()
        matches=[i for i,n in inv.items() if n==g.name]
        if not p.exists():
            if matches or expected: raise ValueError("Provider identity requires review")
            return dict(verified=True,state="absent",project_exists=False)
        marker=p/".ef-identity.json"
        if not marker.is_file(): raise ValueError("Unowned or incomplete project")
        record=json.loads(marker.read_text())
        ident=str(uuid.UUID(record["uuid"]))
        if record.get("blueprint")!=g.digest() or expected!=ident or matches!=[ident]:
            raise ValueError("Identity or blueprint mismatch")
        info=self.call(["VBoxManage","showvminfo",ident,"--machinereadable"])
        if f'UUID="{ident}"' not in info or f'name="{g.name}"' not in info:
            raise ValueError("VirtualBox identity mismatch")
        m=re.search(r'^VMState="([^"]+)"',info,re.M)
        state={"running":"running","poweroff":"stopped","saved":"saved"}.get(m[1] if m else "", "transition")
        return dict(verified=True,identity_verified=True,state=state,uuid=ident)

    def execute(self,g,action,expected,approved):
        if approved!=g.digest(): raise ValueError("Approval mismatch")
        o=self.inspect(g,expected)
        if action=="deploy":
            if o["state"]!="absent": raise ValueError("Guest exists")
            import socket
            with socket.socket() as probe:
                try: probe.bind(("127.0.0.1",g.ssh_port))
                except OSError: raise ValueError("Declared loopback port is occupied")
            boxes=self.call(["vagrant","box","list","--machine-readable"])
            # Explicit local box inventory is required. Never fetch a box implicitly.
            names=[line.split(",",3)[3] for line in boxes.splitlines() if len(line.split(",",3))==4 and line.split(",",3)[2]=="box-name"]
            providers=[line.split(",",3)[3] for line in boxes.splitlines() if len(line.split(",",3))==4 and line.split(",",3)[2]=="box-provider"]
            if g.box not in names or "virtualbox" not in providers:
                raise ValueError("Box is not registered locally")
            p=self.project(g)
            p.mkdir(mode=0o700)
            # JSON string literals are valid Ruby strings for these validated names.
            text=('Vagrant.configure("2") do |config|\n'
                  f'  config.vm.box = {json.dumps(g.box)}\n'
                  '  config.vm.box_check_update = false\n'
                  f'  config.vm.network "forwarded_port", guest: 22, host: {g.ssh_port}, host_ip: "127.0.0.1", auto_correct: false, id: "ssh"\n'
                  f'  config.vm.provider "virtualbox" do |vb|\n'
                  f'    vb.name = {json.dumps(g.name)}\n'
                  f'    vb.cpus = {g.cpus}\n    vb.memory = {g.memory_mib}\n'
                  '  end\nend\n')
            (p/"Vagrantfile").write_text(text)
            self.call(["vagrant","up","--provider=virtualbox","--no-provision"],p)
            ident=(p/".vagrant/machines/default/virtualbox/id").read_text().strip()
            ident=str(uuid.UUID(ident))
            if self.inventory().get(ident)!=g.name: raise ValueError("Created identity unverified")
            (p/".ef-identity.json").write_text(json.dumps(dict(uuid=ident,blueprint=g.digest())))
            return self.inspect(g,ident)
        if not o.get("identity_verified"): raise ValueError("Unverified identity")
        if action=="standby" and o["state"]=="running":
            self.call(["VBoxManage","controlvm",expected,"acpipowerbutton"])
            import time
            for _ in range(60):
                if self.inspect(g,expected)["state"]=="stopped": break
                time.sleep(1)
            after=self.inspect(g,expected)
            if after["state"]!="stopped": raise ValueError("Graceful halt not verified")
            return after
        if action=="start" and o["state"]=="stopped":
            self.call(["vagrant","up","--provider=virtualbox","--no-provision"],self.project(g))
            after=self.inspect(g,expected)
            if after["state"]!="running": raise ValueError("Start not verified")
            return after
        if action=="reconcile" and o["state"]=="running": return o
        raise ValueError("Action does not match observed state")