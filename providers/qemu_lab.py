"""Opt-in local libvirt session lab. No image downloads or broad network changes."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import time
import uuid
import xml.etree.ElementTree as ET

from providers.scoped import identifier

PAGE = "EnderFleet synthetic file fixture\n"
NS = "http://libvirt.org/schemas/domain/qemu/1.0"

class QemuLab:
    def __init__(self, root, base, sha512, port, name, run=subprocess.run, os_profile=None):
        self.root = Path(root).resolve()
        self.base = Path(base).resolve()
        if not self.root.is_dir() or not self.base.is_file() or self.root in self.base.parents:
            raise ValueError("Separate existing lab root and base image required")
        if not re.fullmatch("[0-9a-f]{128}", sha512) or type(port) is not int or not 1024 <= port <= 65535:
            raise ValueError("Invalid image checksum or loopback port")
        self.sha512, self.port, self.name, self.run = sha512, port, identifier(name), run
        if os_profile is not None and (not isinstance(os_profile,dict) or
            set(os_profile)!={"os","release","arch"} or
            any(not isinstance(v,str) or not v for v in os_profile.values())):
            raise ValueError("Invalid OS profile")
        self.os_profile=os_profile
        self.project = self.root / self.name
        if self.project.is_symlink() or self.project.resolve().parent != self.root:
            raise ValueError("Invalid project path")
        self.virsh = ["virsh", "--connect", "qemu:///session"]

    def compatibility(self):
        """Advisory evidence for the declared image; live checks still apply."""
        from os_compatibility import lookup, controller_version
        if not self.os_profile:
            return None
        return lookup(Path(__file__).resolve().parents[1]/"os-compatibility.json",
                      **self.os_profile,provider="qemu",salt=controller_version())

    def call(self, args, timeout=90):
        p = self.run(args, capture_output=True, text=True, timeout=timeout,
                     stdin=subprocess.DEVNULL, check=False)
        if p.returncode:
            raise ValueError("Provider command failed; inspect local provider logs before retry")
        if len(p.stdout) > 2_000_000:
            raise ValueError("Command failed; inspect provider before retry")
        return p.stdout.strip()

    def inventory(self):
        ids = self.call(self.virsh + ["list", "--all", "--uuid"]).splitlines()
        return {i: self.call(self.virsh + ["domname", i]) for i in ids if i}

    def record(self):
        p = self.project / "identity.json"
        if not p.is_file(): return None
        r = json.loads(p.read_text())
        if (str(uuid.UUID(r["uuid"])) != r["uuid"] or r["base"] != str(self.base)
            or r["sha512"] != self.sha512 or r["port"] != self.port or r["name"] != self.name):
            raise ValueError("Identity or blueprint changed")
        return r

    def inspect(self):
        inv = self.inventory()
        matches = [i for i,n in inv.items() if n == self.name]
        r = self.record()
        if not self.project.exists() and not matches:
            return {"state":"absent"}
        if (r and not matches and r["uuid"] not in inv and
                (self.project / "detached.json").is_file()):
            detached=json.loads((self.project / "detached.json").read_text())
            if detached != {"uuid":r["uuid"]}:
                raise ValueError("Detached identity mismatch")
            return {"state":"detached","uuid":r["uuid"]}
        if not r or matches != [r["uuid"]] or inv.get(r["uuid"]) != self.name:
            raise ValueError("Unverified or partial guest; inspect manually")
        xml = ET.fromstring(self.call(self.virsh + ["dumpxml", r["uuid"]]))
        if (xml.findtext("uuid") != r["uuid"] or xml.findtext("name") != self.name or
            xml.findtext("memory") != "2097152" or xml.findtext("vcpu") != "1"):
            raise ValueError("Domain identity mismatch")
        disk = xml.find("./devices/disk[@device='disk']/source")
        args = [e.get("value") for e in xml.findall("./{%s}commandline/{%s}arg" % (NS,NS))]
        if disk is None or disk.get("file") != str(self.project / "disk.qcow2") or (
            f"user,id=efnet,hostfwd=tcp:127.0.0.1:{self.port}-:22" not in args):
            raise ValueError("Domain configuration drift")
        state = self.call(self.virsh + ["domstate", r["uuid"]])
        info = self.call(self.virsh + ["dominfo", r["uuid"]])
        saved = bool(re.search(r"Managed save:\s+yes", info))
        return {"state":{"running":"running","shut off":"stopped"}.get(state,"unknown"),
                "uuid":r["uuid"], "managed_save":saved}

    def deploy(self):
        if self.inspect()["state"] != "absent": raise ValueError("Guest already exists")
        import socket
        with socket.socket() as s:
            try: s.bind(("127.0.0.1", self.port))
            except OSError: raise ValueError("Loopback port occupied") from None
        h = hashlib.sha512()
        with self.base.open("rb") as f:
            for block in iter(lambda:f.read(1024*1024), b""): h.update(block)
        if h.hexdigest() != self.sha512: raise ValueError("Base checksum mismatch")
        self.project.mkdir(mode=0o700)
        ident = str(uuid.uuid4())
        # Journal before creation. Partial projects fail closed on the next inspection.
        record = dict(uuid=ident,base=str(self.base),sha512=self.sha512,port=self.port,name=self.name)
        (self.project/"identity.json").write_text(json.dumps(record))
        for key in ("client","host"):
            self.call(["ssh-keygen","-q","-t","ed25519","-N","","-f",str(self.project/key)])
        pub=(self.project/"client.pub").read_text().strip()
        hostpub=(self.project/"host.pub").read_text().strip()
        hostprivate=(self.project/"host").read_text()
        cloud = {"hostname":self.name,"users":[{"name":"labadmin","shell":"/bin/bash",
            "sudo":"ALL=(ALL) NOPASSWD:ALL","ssh_authorized_keys":[pub]}],
            "ssh_pwauth":False,"disable_root":True,"ssh_deletekeys":True,
            "ssh_keys":{"ed25519_private":hostprivate,"ed25519_public":hostpub}}
        (self.project/"user-data").write_text("#cloud-config\n"+json.dumps(cloud))
        os.chmod(self.project/"user-data",0o600)
        (self.project/"meta-data").write_text(f"instance-id: {ident}\nlocal-hostname: {self.name}\n")
        (self.project/"known_hosts").write_text(f"[127.0.0.1]:{self.port} "+ " ".join(hostpub.split()[:2])+"\n")
        self.call(["genisoimage","-quiet","-output",str(self.project/"seed.iso"),"-volid","cidata",
                   "-joliet","-rock",str(self.project/"user-data"),str(self.project/"meta-data")])
        self.call(["qemu-img","create","-f","qcow2","-F","qcow2","-b",str(self.base),
                   str(self.project/"disk.qcow2"),"12G"])
        domain=ET.Element("domain",type="kvm")
        for tag,value in (("name",self.name),("uuid",ident),("memory","2097152"),
                          ("vcpu","1")): ET.SubElement(domain,tag).text=value
        osnode=ET.SubElement(domain,"os"); ET.SubElement(osnode,"type",arch="x86_64").text="hvm"
        devices=ET.SubElement(domain,"devices")
        for file,device,target,bus,fmt in (("disk.qcow2","disk","vda","virtio","qcow2"),
                                            ("seed.iso","cdrom","sda","sata","raw")):
            d=ET.SubElement(devices,"disk",type="file",device=device)
            ET.SubElement(d,"driver",name="qemu",type=fmt)
            ET.SubElement(d,"source",file=str(self.project/file))
            ET.SubElement(d,"target",dev=target,bus=bus)
            if device=="cdrom": ET.SubElement(d,"readonly")
        ET.register_namespace("qemu",NS)
        q=ET.SubElement(domain,"{%s}commandline"%NS)
        for arg in ("-netdev",f"user,id=efnet,hostfwd=tcp:127.0.0.1:{self.port}-:22",
                    "-device","virtio-net-pci,netdev=efnet,addr=0x1a"):
            ET.SubElement(q,"{%s}arg"%NS,value=arg)
        xmlpath=self.project/"domain.xml"; xmlpath.write_text(ET.tostring(domain,encoding="unicode"))
        self.call(self.virsh+["define",str(xmlpath)])
        self.call(self.virsh+["start",ident])
        return self.inspect()

    def execute(self, operation, reviewed):
        o=self.inspect()
        if o!=reviewed: raise ValueError("Provider observation changed")
        if operation=="deploy" and o["state"]=="absent": return self.deploy()
        if operation=="reconcile" and o["state"]=="running": return o
        if operation=="undeploy" and o["state"]=="stopped":
            # Remove registration only. Preserve the project, disk and external data.
            marker=self.project/"detached.json"
            if marker.exists(): raise ValueError("Unexpected detach journal")
            info=self.call(self.virsh+["dominfo",o["uuid"]])
            args=self.virsh+["undefine",o["uuid"]]
            if re.search(r"Managed save:\s+yes",info):
                raise ValueError("Saved memory requires separate review before detaching")
            self.call(args)
            if o["uuid"] in self.inventory():
                raise ValueError("Undefine outcome unverified")
            marker.write_text(json.dumps({"uuid":o["uuid"]}))
            return self.inspect()
        if operation=="start" and o["state"]=="stopped": cmd="start"; wanted="running"
        elif operation=="standby" and o["state"]=="running": cmd="shutdown"; wanted="stopped"
        else: raise ValueError("Operation not valid")
        if cmd=="shutdown":
            # Lab standby saves RAM and disk state for a reversible resume.
            # This is not a guest OS shutdown.
            cmd="managedsave"
        self.call(self.virsh+[cmd,o["uuid"]],timeout=180)
        for _ in range(120):
            after=self.inspect()
            if after["state"]==wanted: return after
            time.sleep(1)
        raise ValueError("Outcome unverified; inspect before retry")

    def ssh(self, command):
        o=self.inspect()
        if o["state"]!="running": raise ValueError("Guest not running")
        return self.call(["ssh","-p",str(self.port),"-i",str(self.project/"client"),
            "-o","BatchMode=yes","-o","IdentitiesOnly=yes","-o","StrictHostKeyChecking=yes",
            "-o","UserKnownHostsFile="+str(self.project/"known_hosts"),"labadmin@127.0.0.1",command])

    def salt(self, function, *args):
        # Only fixed, internally selected functions are accepted.
        if function not in ("test.ping","state.apply"): raise ValueError("Unsupported lab function")
        if self.ssh("sudo -n true && cloud-init status --wait") .find("status: done")<0:
            raise ValueError("Guest bootstrap not ready")
        cfg=self.project/"salt"; cfg.mkdir(mode=0o700,exist_ok=True)
        roots=cfg/"states"; roots.mkdir(exist_ok=True)
        (roots/"file_lab.sls").write_text("""/opt/enderfleet-demo/message.txt:
  file.managed:
    - makedirs: true
    - mode: '0644'
    - contents: 'EnderFleet synthetic file fixture'
/etc/systemd/system/enderfleet-file-lab.service:
  file.managed:
    - mode: '0644'
    - contents: |
        [Unit]
        Description=EnderFleet synthetic file lab
        [Service]
        ExecStart=/usr/bin/python3 -m http.server 8088 --bind 127.0.0.1 --directory /opt/enderfleet-demo
        DynamicUser=yes
        NoNewPrivileges=yes
        [Install]
        WantedBy=multi-user.target
enderfleet-file-lab-reload:
  cmd.run:
    - name: systemctl daemon-reload
    - onchanges:
      - file: /etc/systemd/system/enderfleet-file-lab.service
enderfleet-file-lab:
  service.running:
    - name: enderfleet-file-lab
    - enable: true
    - require:
      - cmd: enderfleet-file-lab-reload
      - file: /opt/enderfleet-demo/message.txt
""")
        (cfg/"master").write_text(json.dumps({"log_file":str(cfg/"ssh.log"),"cachedir":str(cfg/"cache"),"pki_dir":str(cfg/"pki"),
            "sock_dir":str(cfg/"sock"),"file_roots":{"base":[str(roots)]},"roster_file":str(cfg/"roster")}))
        (cfg/"roster").write_text(json.dumps({self.name:{"host":"127.0.0.1","port":self.port,
            "user":"labadmin","priv":str(self.project/"client")}}))
        wrapper=cfg/"salt-ssh-lab.py"
        wrapper.write_text("""import multiprocessing
multiprocessing.set_start_method('fork')
import salt.utils.url
_create = salt.utils.url.create
def create(path, saltenv=None):
    # Python 3.14 changed urlunparse('file', ...) for relative paths.
    # Salt's URL helper expects the three-slash file URL form.
    from urllib.parse import urlencode
    path = path.replace('\\\\', '/')
    return 'salt://' + path + ('?' + urlencode({'saltenv':saltenv}) if saltenv else '')
salt.utils.url.create = create
from salt.scripts import salt_ssh
if __name__ == '__main__': salt_ssh()
""")
        import sys
        return self.call([sys.executable,str(wrapper),"-c",str(cfg),"--log-file="+str(cfg/"ssh.log"),"--sudo","--rand-thin-dir",
            "--ssh-option=BatchMode=yes","--ssh-option=IdentitiesOnly=yes",
            "--ssh-option=StrictHostKeyChecking=yes",
            "--ssh-option=UserKnownHostsFile="+str(self.project/"known_hosts"),
            "--out=json",self.name,function,*args],timeout=180)
