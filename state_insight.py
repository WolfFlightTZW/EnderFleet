"""Read-only state evidence, bounded monitoring policy and reviewable adoption drafts."""
import hashlib
import json
import re
import shlex
import time
from dataclasses import dataclass, asdict
from pathlib import Path




import subprocess
from inventory_audit import result_value
from discovery import discover, ID
from salt_transport import ssh_options
import yaml

NAME=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.+-]{0,79}")
DEFAULTS={"reachability":60,"service":300,"drift":900,"updates":3600}

def safe_name(value):
    if not isinstance(value,str) or not NAME.fullmatch(value):
        raise ValueError("Invalid name")
    return value

def compare(low,packages,services):
    if not isinstance(low,list) or not isinstance(packages,dict) or not isinstance(services,list):
        raise ValueError("Incomplete state or observation")
    managed=[]; declared_packages=set(); declared_services=set()
    for chunk in low:
        if not isinstance(chunk,dict): continue
        state,fun,name=chunk.get("state"),chunk.get("fun"),chunk.get("name")
        if not isinstance(state,str) or not isinstance(fun,str): continue
        managed.append({"id":str(chunk.get("__id__",""))[:120],"sls":str(chunk.get("__sls__",""))[:120],
                        "state":state+"."+fun,"name":str(name or "")[:120]})
        if state=="pkg" and fun in ("installed","present") and isinstance(name,str):
            declared_packages.add(name)
        if state=="service" and fun in ("running","enabled") and isinstance(name,str):
            declared_services.add(name)
    return {"managed":managed[:500],"managed_count":len(managed),
            "observed_unmanaged_packages":sorted(set(packages)-declared_packages)[:500],
            "observed_unmanaged_services":sorted(set(services)-declared_services)[:200],
            "note":"Unmatched observations may be indirectly managed. Ownership and workload are unverified."}

def inspect(config,target,transport):
    start=time.monotonic()
    facts={}; errors={}
    for fn in ("state.show_top","state.show_lowstate","pkg.list_pkgs","service.get_running"):
        try: facts[fn]=salt_read(config,target,transport,fn)
        except (OSError,ValueError,subprocess.SubprocessError) as e: errors[fn]=type(e).__name__
    result={"target":target,"transport":transport,"checked":time.time(),"duration_seconds":round(time.monotonic()-start,3),
            "top":facts.get("state.show_top"),"errors":errors}
    if errors: result["comparison"]=None
    else: result["comparison"]=compare(facts["state.show_lowstate"],facts["pkg.list_pkgs"],facts["service.get_running"])
    return result

def draft(package,service,install,run,enable,version=""):
    package=safe_name(package); service=safe_name(service)
    if any(type(x) is not bool for x in (install,run,enable)): raise ValueError("Explicit choices required")
    if version and (not isinstance(version,str) or not NAME.fullmatch(version)): raise ValueError("Invalid version")
    states={}
    if install:
        states["adopt_package"]={"pkg":["installed",{"name":package},*([{"version":version}] if version else [])]}
    if run or enable:
        states["adopt_service"]={"service":["running" if run else "enabled",{"name":service},
            {"enable":enable},*([{"require":[{"pkg":"adopt_package"}]}] if install else [])]}
    if not states: raise ValueError("Select at least one desired setting")
    sls=yaml.safe_dump(states,sort_keys=False)
    pillar=yaml.safe_dump({"enderfleet_adoption":{"package":package,"service":service}},sort_keys=False)
    return {"sls":sls,"pillar":pillar,"sha256":hashlib.sha256(sls.encode()).hexdigest(),
            "status":"Draft only. Review dependencies, configuration and data before preview or application."}

def intervals(overrides=None):
    result=DEFAULTS.copy()
    if overrides:
        if not isinstance(overrides,dict) or set(overrides)-set(DEFAULTS): raise ValueError("Invalid check type")
        for key,value in overrides.items():
            if type(value) is not int or not 30<=value<=86400: raise ValueError("Interval outside bounds")
            result[key]=value
    return result

def effective_policy(fleet=None,device=None,state=None):
    result=intervals()
    for item in (fleet,device,state): result=intervals({**result,**(item or {})})
    return result

def next_check(last,kind,policy,failures=0,pressure=False,standby=False):
    if standby: return None
    if kind not in DEFAULTS or not 0<=failures<=20: raise ValueError("Invalid check")
    return last+min(86400,policy[kind]*max(1,2**min(failures,5))*(2 if pressure else 1))

def authority(default,device=None,state=None,revoked=False):
    modes=("notify","preview","automatic")
    if revoked or default not in modes or device not in (*modes,None) or state not in (*modes,None):
        return "notify"
    if state is not None: return state
    return device or default




from inventory_audit import result_value
from discovery import discover, ID
from salt_transport import ssh_options
# Portable single-master observation adapter.
def salt_read(config,target,transport,function,args=()):
    if not isinstance(target,str) or not ID.fullmatch(target): raise ValueError("Invalid target")
    inv=discover(config)
    if target in inv.get("duplicates",[]) or {"id":target,"transport":transport} not in inv["targets"]: raise ValueError("Unknown target")
    if transport not in ("salt-ssh","salt-minion") or function not in ("state.show_top","state.show_lowstate","pkg.list_pkgs","service.get_running","test.ping","pkg.list_upgrades") or args: raise ValueError("Unsupported query")
    cmd=["salt-ssh" if transport=="salt-ssh" else "salt","-c",str(config),"--out=json"]
    if transport=="salt-ssh": cmd+=ssh_options()
    p=subprocess.run(cmd+["-L",target,function],capture_output=True,text=True,timeout=45,stdin=subprocess.DEVNULL)
    if p.returncode or len(p.stdout)>2000000: raise ValueError("Query failed")
    return result_value(p.stdout,target)

def inspect(config,target,transport):
    start=time.monotonic(); facts={}; errors={}
    for fn in ("state.show_top","state.show_lowstate","pkg.list_pkgs","service.get_running"):
        try: facts[fn]=salt_read(config,target,transport,fn)
        except (OSError,ValueError,subprocess.SubprocessError) as e: errors[fn]=type(e).__name__
    return dict(target=target,transport=transport,checked=time.time(),duration_seconds=round(time.monotonic()-start,3),
        top=facts.get("state.show_top"),errors=errors,comparison=None if errors else compare(facts["state.show_lowstate"],facts["pkg.list_pkgs"],facts["service.get_running"]))

