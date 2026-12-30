"""Opt-in disposable Docker fixture. Never pulls images or removes unowned resources."""
import json
import re
import secrets
import subprocess
from pathlib import Path

IMAGE="alpine@sha256:d9e853e87e55526f6b2917df91a2115c36dd7c696a35be12163d44e6e2a4b6bc"
NAME="ef-v02-disposable-web"
PAGE="EnderFleet synthetic fixture"

class DockerLab:
    def __init__(self, root, runner=subprocess.run, sudo=False, *, name=NAME, image=IMAGE, script=None, page=PAGE):
        self.root=Path(root).resolve()
        if not self.root.is_dir(): raise ValueError("Existing isolated lab root required")
        self.run=runner
        self.prefix=(["sudo","-n"] if sudo else [])+["docker"]
        if not re.fullmatch(r'ef-[a-z0-9-]{3,48}',name) or not re.fullmatch(r'[a-z0-9./_-]+@sha256:[0-9a-f]{64}',image):
            raise ValueError('Invalid reviewed container identity')
        self.name=name;self.image=image;self.script=script;self.page=page

    def call(self, args):
        p=self.run(self.prefix+args,capture_output=True,text=True,timeout=90,
                   stdin=subprocess.DEVNULL,check=False)
        if p.returncode or len(p.stdout)>2_000_000:
            raise ValueError("Docker outcome unverified; inspect before retry")
        return p.stdout.strip()

    def record(self):
        p=self.root/"identity.json"
        if not p.exists(): return None
        r=json.loads(p.read_text())
        if not re.fullmatch("[0-9a-f]{64}",r.get("id","")) or not re.fullmatch("[0-9a-f]{32}",r.get("owner","")):
            raise ValueError("Invalid ownership record")
        return r

    def inspect(self):
        r=self.record()
        rows=self.call(["container","ls","-a","--no-trunc","--format","{{.ID}} {{.Names}}"]).splitlines()
        matches=[line.split()[0] for line in rows if line.split()[-1:]==[self.name]]
        if not matches and not r: return {"state":"absent"}
        if not r or matches!=[r["id"]]: raise ValueError("Container ownership mismatch")
        items=json.loads(self.call(["container","inspect",r["id"]]))
        if len(items)!=1: raise ValueError("Invalid container inspection")
        i=items[0]; labels=i.get("Config",{}).get("Labels") or {}
        if (i.get("Id")!=r["id"] or i.get("Name")!="/"+self.name or
            labels.get("org.enderfleet.acceptance")!=r["owner"] or
            i.get("Image")!=r["image_id"]):
            raise ValueError("Container identity mismatch")
        state={"running":"running","exited":"stopped","created":"stopped"}.get(i["State"]["Status"],"unknown")
        return {"state":state,"id":r["id"],"image_id":r["image_id"]}

    def execute(self, operation, reviewed):
        observed=self.inspect()
        if observed!=reviewed: raise ValueError("Observation changed")
        if operation=="deploy" and observed["state"]=="absent":
            image=json.loads(self.call(["image","inspect",self.image]))
            if len(image)!=1 or not re.fullmatch("sha256:[0-9a-f]{64}",image[0]["Id"]):
                raise ValueError("Pinned local image unavailable")
            owner=secrets.token_hex(16)
            # Journal intent before creation. A partial operation requires inspection.
            intent=self.root/"intent.json"
            with intent.open("x") as f: json.dump({"owner":owner,"image_id":image[0]["Id"]},f)
            # BusyBox nc is available in the pinned minimal image; no network
            # namespace or host port is shared. Return a fixed synthetic response.
            script="while true; do printf 'HTTP/1.1 200 OK\\r\\nConnection: close\\r\\n\\r\\nEnderFleet synthetic fixture\\n' | busybox nc -l -p 8080; done"
            script=self.script or script
            ident=self.call(["container","create","--name",self.name,"--label","org.enderfleet.acceptance="+owner,
                "--network","none","--read-only","--user","65534:65534","--cap-drop","ALL",
                "--security-opt","no-new-privileges","--cpus","0.5","--memory","128m",
                "--pids-limit","32","--tmpfs","/tmp:rw,nosuid,nodev,noexec,size=8m",
                "--pull","never",image[0]["Id"],"sh","-c",script])
            if not re.fullmatch("[0-9a-f]{64}",ident): raise ValueError("Unknown created identity")
            with (self.root/"identity.json").open("x") as f:
                json.dump({"id":ident,"owner":owner,"image_id":image[0]["Id"]},f)
            self.inspect()
            self.call(["container","start",ident])
            after=self.inspect()
            if after["state"]!="running": raise ValueError("Container exited; inspect logs before retry")
            self.proof()
            return after
        if operation=="reconcile" and observed["state"]=="running": return observed
        if operation=="standby" and observed["state"]=="running":
            self.call(["container","stop","--time","10",observed["id"]])
        elif operation=="start" and observed["state"]=="stopped":
            self.call(["container","start",observed["id"]])
        elif operation=="remove" and observed["state"]=="stopped":
            self.call(["container","rm",observed["id"]])
            if self.call(["container","ls","-a","--no-trunc","--format","{{.ID}}"]).find(observed["id"])!=-1:
                raise ValueError("Removal unverified")
            (self.root/"identity.json").unlink()
            (self.root/"intent.json").unlink()
            return self.inspect()
        else: raise ValueError("Operation not permitted in current state")
        return self.inspect()

    def proof(self):
        o=self.inspect()
        if o["state"]!="running": raise ValueError("Fixture is not running")
        result=self.call(["container","exec",o["id"],"busybox","wget","-qO-","http://127.0.0.1:8080/"])
        if result!=self.page: raise ValueError("Application proof failed")
        return {"id":o["id"],"http_body":result,"verified":True}
