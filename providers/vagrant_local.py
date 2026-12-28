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
        if not marker.is_file():
            if expected: raise ValueError("Missing identity marker")
            intent=p/".ef-deploy-intent.json"
            if not intent.is_file() or json.loads(intent.read_text())!={"blueprint":g.digest(),"name":g.name}:
                raise ValueError("Missing or mismatched deployment intent")
            idpath=p/".vagrant/machines/default/virtualbox/id"
            vf=p/"Vagrantfile"
            if not idpath.is_file() or not vf.is_file() or vf.read_text()!=self.template(g):
                raise ValueError("Unowned or incomplete project")
            ident=str(uuid.UUID(idpath.read_text().strip()))
            if matches!=[ident]: raise ValueError("Partial project identity mismatch")
            info=self.call(["VBoxManage","showvminfo",ident,"--machinereadable"])
            lines=set(info.splitlines())
            if (f'UUID="{ident}"' not in lines or f'name="{g.name}"' not in lines
                or f'memory={g.memory_mib}' not in lines or f'cpus={g.cpus}' not in lines
                or f'"ssh,tcp,127.0.0.1,{g.ssh_port},,22"' not in info
                or 'nic1="nat"' not in lines
                or any(line.startswith('nic') and '="none"' not in line
                       for line in lines if re.match(r"nic[2-8]=",line))):
                raise ValueError("Partial project configuration mismatch")
            return dict(verified=True,identity_verified=True,state="partial",uuid=ident,project_exists=True)
        record=json.loads(marker.read_text())
        ident=str(uuid.UUID(record["uuid"]))
        if record.get("blueprint")!=g.digest() or expected!=ident or matches!=[ident]:
            raise ValueError("Identity or blueprint mismatch")
        actual_id=p/".vagrant/machines/default/virtualbox/id"
        if not actual_id.is_file() or actual_id.read_text().strip()!=ident:
            raise ValueError("Vagrant project identity mismatch")
        info=self.call(["VBoxManage","showvminfo",ident,"--machinereadable"])
        if (f'UUID="{ident}"' not in info.splitlines() or
            f'name="{g.name}"' not in info.splitlines()):
            raise ValueError("VirtualBox identity mismatch")
        if (f'memory={g.memory_mib}' not in info.splitlines() or
            f'cpus={g.cpus}' not in info.splitlines() or
            f'"ssh,tcp,127.0.0.1,{g.ssh_port},,22"' not in info or
            'nic1="nat"' not in info.splitlines()):
            raise ValueError("Verified guest configuration drifted")
        m=re.search(r'^VMState="([^"]+)"',info,re.M)
        state={"running":"running","poweroff":"stopped","saved":"saved"}.get(m[1] if m else "", "transition")
        return dict(verified=True,identity_verified=True,state=state,uuid=ident)

    def template(self,g):
        # JSON string literals are valid Ruby strings for these validated names.
        text=('Vagrant.configure("2") do |config|\n'
              f'  config.vm.box = {json.dumps(g.box)}\n'
              f'  config.vm.box_version = {json.dumps(g.box_version)}\n'
              '  config.vm.box_check_update = false\n'
              '  config.vm.synced_folder ".", "/vagrant", disabled: true\n'
              f'  config.vm.network "forwarded_port", guest: 22, host: {g.ssh_port}, host_ip: "127.0.0.1", auto_correct: false, id: "ssh"\n'
              f'  config.vm.provider "virtualbox" do |vb|\n'
              f'    vb.name = {json.dumps(g.name)}\n'
              f'    vb.cpus = {g.cpus}\n    vb.memory = {g.memory_mib}\n'
              '  end\nend\n')
        return text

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
            boxes_found=[]
            item={}
            for line in boxes.splitlines():
                parts=line.split(",",3)
                if len(parts)!=4: continue
                kind,value=parts[2],parts[3]
                if kind=="box-name":
                    if item: boxes_found.append(item)
                    item={"name":value}
                elif kind in ("box-provider","box-version") and item:
                    item[kind]=value
            if item: boxes_found.append(item)
            if not any(b.get("name")==g.box and b.get("box-provider")=="virtualbox"
                       and b.get("box-version")==g.box_version for b in boxes_found):
                raise ValueError("Pinned box is not registered locally")
            p=self.project(g)
            p.mkdir(mode=0o700)
            text=self.template(g)
            (p/".ef-deploy-intent.json").write_text(json.dumps({"blueprint":g.digest(),"name":g.name}),encoding="utf-8")
            (p/"Vagrantfile").write_text(text,encoding="utf-8")
            self.call(["vagrant","up","--provider=virtualbox","--no-provision"],p)
            ident=(p/".vagrant/machines/default/virtualbox/id").read_text().strip()
            ident=str(uuid.UUID(ident))
            if self.inventory().get(ident)!=g.name: raise ValueError("Created identity unverified")
            (p/".ef-identity.json").write_text(json.dumps(dict(uuid=ident,blueprint=g.digest())))
            return self.inspect(g,ident)
        if action=="recover" and o["state"]=="partial" and expected is None:
            (self.project(g)/".ef-identity.json").write_text(
                json.dumps(dict(uuid=o["uuid"],blueprint=g.digest())))
            return self.inspect(g,o["uuid"])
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
            # Start the already verified UUID without invoking Vagrant provisioning.
            self.call(["VBoxManage","startvm",expected,"--type=headless"])
            import time
            for _ in range(60):
                after=self.inspect(g,expected)
                if after["state"]=="running": return after
                time.sleep(1)
            raise ValueError("Start not verified")
        if action=="reconcile" and o["state"]=="running": return o
        raise ValueError("Action does not match observed state")