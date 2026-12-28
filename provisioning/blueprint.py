"""Provider-neutral single guest blueprint. No implicit provisioning."""
from dataclasses import dataclass, asdict
import hashlib
import json
import re

@dataclass(frozen=True)
class Guest:
    name: str
    provider: str
    box: str
    cpus: int = 1
    memory_mib: int = 2048
    ssh_port: int = 2249
    box_version: str = "0"

    def __post_init__(self):
        if not re.fullmatch(r"[a-z][a-z0-9-]{1,47}", self.name):
            raise ValueError("Invalid guest name")
        if self.provider != "virtualbox":
            raise ValueError("Unsupported provider")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./-]{0,100}", self.box) or ".." in self.box:
            raise ValueError("Invalid locally registered box")
        if not isinstance(self.box_version,str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,3}",self.box_version):
            raise ValueError("Invalid pinned box version")
        if type(self.cpus) is not int or not 1 <= self.cpus <= 4:
            raise ValueError("CPU outside lab bounds")
        if type(self.ssh_port) is not int or not 1024 <= self.ssh_port <= 65535:
            raise ValueError("Invalid loopback SSH port")
        if type(self.memory_mib) is not int or not 512 <= self.memory_mib <= 8192:
            raise ValueError("Memory outside lab bounds")

    def digest(self):
        return hashlib.sha256(json.dumps(asdict(self),sort_keys=True).encode()).hexdigest()

def plan(guest, observed):
    if not observed or observed.get("verified") is not True:
        return {"action":"inspect","allowed":False,"reason":"Provider inventory unverified"}
    state=observed.get("state")
    if state=="absent" and not observed.get("uuid") and not observed.get("project_exists"):
        return {"action":"deploy","allowed":True}
    if not observed.get("uuid") or not observed.get("identity_verified"):
        return {"action":"inspect","allowed":False,"reason":"Identity requires review"}
    return {"running":{"action":"standby","allowed":True},
            "stopped":{"action":"start","allowed":True}}.get(
                state,{"action":"inspect","allowed":False,"reason":"Unknown provider state"})