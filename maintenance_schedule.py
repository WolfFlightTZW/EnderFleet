"""Compile reviewed scheduler choices to narrow Salt declarations."""
import hashlib
import json
import re
from scheduled_policy import due_time
from state_insight import safe_name
import yaml

# Salt os_family values. Package and service names are distribution defaults.
LINUX={"Arch":("cronie","cronie"),"Debian":("cron","cron"),
       "RedHat":("cronie","crond"),"Suse":("cron","cron")}

def capabilities(facts):
    if not isinstance(facts,dict):raise ValueError("Scheduler facts required")
    family=facts.get("os_family")
    if family not in LINUX:
        return dict(controller=True,resident=[],reason="No verified cron adapter")
    package,service=LINUX[family]
    installed=package in facts.get("packages",[])
    active=facts.get("services",{}).get(service) is True
    return dict(controller=True,resident=["cron"] if installed and active else [],
        cron_prerequisite=dict(package=package,service=service,installed=installed,active=active))

def build_plan(target,state,revision,schedule,mode,facts,now,reboot=False,prerequisite=False):
    for v in (target,state,revision):safe_name(v)
    if type(reboot) is not bool or type(prerequisite) is not bool:
        raise ValueError("Explicit policy choices required")
    due=due_time(schedule,now)
    caps=capabilities(facts)
    if mode not in ("controller","cron"):raise ValueError("Unsupported scheduler")
    if mode=="cron" and mode not in caps["resident"]:
        pre=caps.get("cron_prerequisite")
        if not prerequisite or not pre:raise ValueError("Review scheduler prerequisite first")
        if facts.get("os_family")=="Arch" and not pre["installed"]:
            raise ValueError("Review a full system upgrade before installing Cronie")
    plan=dict(target=target,state=state,revision=revision,schedule=schedule,mode=mode,
              due=due,reboot=reboot,prerequisite=prerequisite,capabilities=caps)
    plan["digest"]=hashlib.sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest()
    return plan

def owned(plan):
    digest=plan.get("digest","")
    if not re.fullmatch("[0-9a-f]{64}",digest):raise ValueError("Invalid plan digest")
    return "enderfleet-maintenance-"+digest[:20],"/usr/local/libexec/enderfleet-maintenance-run "+digest

def resident_sls(plan,facts):
    if plan["mode"]!="cron" or facts.get("runner_verified") is not True:
        raise ValueError("Verified resident runner required")
    name,command=owned(plan)
    pre=plan["capabilities"]["cron_prerequisite"]
    states={}
    if not pre["installed"]:
        if not plan["prerequisite"] or facts.get("os_family")=="Arch":
            raise ValueError("Reviewed package transaction required")
        states[name+"-package"]={"pkg.installed":[{"name":pre["package"]}]}
    req=[{"pkg":name+"-package"}] if states else []
    states[name+"-service"]={"service.running":[{"name":pre["service"]},{"enable":True},{"require":req}]}
    states[name]={"cron.present":[{"name":command},{"user":"root"},{"minute":"*"},
                    {"identifier":name},{"require":[{"service":name+"-service"}]}]}
    return yaml.safe_dump(states,sort_keys=False)

def absent_sls(plan):
    name,command=owned(plan)
    return yaml.safe_dump({name:{"cron.absent":[{"name":command},{"user":"root"},
        {"identifier":name}]}},sort_keys=False)
