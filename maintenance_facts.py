"""Bounded scheduler discovery via the enrolled Salt transport."""
import json
import subprocess
from discovery import discover
from inventory_audit import result_value
from salt_transport import ssh_options
from maintenance_schedule import LINUX

def inspect(config,target,runner=subprocess.run):
    inv=discover(config)
    matches=[t for t in inv["targets"] if t["id"]==target]
    if target in inv.get("duplicates",[]) or len(matches)!=1:
        raise ValueError("Unknown or ambiguous target")
    transport=matches[0]["transport"]
    cmd=["salt-ssh" if transport=="salt-ssh" else "salt","-c",str(config),"--out=json"]
    if transport=="salt-ssh":cmd+=ssh_options()
    else:cmd+=["-t","20"]
    def query(fn,*args):
        p=runner(cmd+["-L",target,fn,*args],capture_output=True,text=True,
                 timeout=60,stdin=subprocess.DEVNULL)
        if p.returncode or len(p.stdout)>4_000_000:raise ValueError("Discovery unavailable")
        return result_value(p.stdout,target)
    g=query("grains.item","os_family","init")
    family=g.get("os_family")
    if family not in LINUX:return dict(os_family=family,packages=[],services={},init=g.get("init"))
    package,service=LINUX[family]
    version=query("pkg.version",package)
    active=query("service.status",service)
    return dict(os_family=family,init=g.get("init"),packages=[package] if version else [],
                services={service:active is True})
