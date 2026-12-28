"""Bounded lifecycle for explicitly enrolled local lab resources.

No creation, deletion, shell, package installation or network configuration.
"""
import re
import subprocess
import uuid

def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9-]{1,47}", value):
        raise ValueError("Invalid resource name")
    return value

def checked_uuid(value):
    try:
        result = str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid resource UUID") from None
    if result != value:
        raise ValueError("Canonical UUID required")
    return result

class ScopedProvider:
    def __init__(self, kind, name, identity, runner=subprocess.run):
        if kind not in ("libvirt", "docker"):
            raise ValueError("Unsupported provider")
        self.kind, self.name, self.run = kind, identifier(name), runner
        if kind == "libvirt":
            self.identity = checked_uuid(identity)
        elif isinstance(identity,str) and re.fullmatch(r"[0-9a-f]{64}",identity):
            self.identity = identity
        else:
            raise ValueError("Full container ID required")

    def call(self, args):
        p=self.run(args, capture_output=True, text=True, timeout=45,
                   stdin=subprocess.DEVNULL, check=False)
        if p.returncode or len(p.stdout)>2_000_000:
            raise ValueError("Provider unavailable or result invalid")
        return p.stdout.strip()

    def inspect(self):
        if self.kind=="libvirt":
            # The session connection cannot silently fall back to system libvirt.
            base=["virsh","--connect","qemu:///session"]
            name=self.call(base+["domname",self.identity])
            ident=self.call(base+["domuuid",self.name])
            if name!=self.name or ident!=self.identity:
                raise ValueError("Libvirt identity mismatch")
            state=self.call(base+["domstate",self.identity])
            state={"running":"running","shut off":"stopped"}.get(state,"unknown")
        else:
            import json
            raw=self.call(["docker","container","inspect",self.identity])
            data=json.loads(raw)
            if not isinstance(data,list) or len(data)!=1: raise ValueError("Invalid inspect")
            item=data[0]
            if (item.get("Id")!=self.identity or item.get("Name")!="/"+self.name or
                item.get("Config",{}).get("Labels",{}).get("org.enderfleet.lab")!="true"):
                raise ValueError("Container identity or lab label mismatch")
            state={"running":"running","exited":"stopped","created":"stopped"}.get(
                item.get("State",{}).get("Status"),"unknown")
        return dict(provider=self.kind,name=self.name,identity=self.identity,state=state)

    def execute(self, operation, reviewed):
        observed=self.inspect()
        if observed!=reviewed: raise ValueError("Resource changed since preview")
        if operation=="reconcile" and observed["state"]=="running": return observed
        if operation=="start" and observed["state"]=="stopped":
            args=(["virsh","--connect","qemu:///session","start",self.identity]
                  if self.kind=="libvirt" else ["docker","container","start",self.identity])
        elif operation=="standby" and observed["state"]=="running":
            args=(["virsh","--connect","qemu:///session","shutdown",self.identity]
                  if self.kind=="libvirt" else ["docker","container","stop","--time","30",self.identity])
        else:
            raise ValueError("Operation does not match state")
        self.call(args)
        # Shutdown can be asynchronous. Never claim completion before observation.
        import time
        wanted="running" if operation=="start" else "stopped"
        for _ in range(30):
            observed=self.inspect()
            if observed["state"]==wanted: return observed
            time.sleep(1)
        raise ValueError("Outcome unverified; inspect before retry")
