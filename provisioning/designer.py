"""Bounded conversational planning. Outputs drafts only; never invokes providers."""
import re
import yaml
from providers.scoped import identifier

ROLES={"web":("nginx","nginx"),"database":("postgresql","postgresql"),"worker":("cron","cron")}


def discuss(goal, facts=None, decisions=None):
    if not isinstance(goal,str) or not 10<=len(goal.strip())<=4000:
        raise ValueError("Enter a goal and background of 10–4000 characters")
    facts=facts or {}
    decisions=decisions or {}
    if not isinstance(facts,dict) or set(facts)-{"capacity"}:
        raise ValueError("Invalid observed facts")
    if not isinstance(decisions,dict) or set(decisions)-{"name","role","cpus","memory_mib","placement","dependencies"}:
        raise ValueError("Invalid decisions")
    goal=goal.strip()
    inferred=[r for r,words in {"web":("web","nginx","http"),"database":("database","postgres"),"worker":("worker","cron")}.items()
              if any(w in goal.lower() for w in words)]
    questions=[]
    for field,question in (("role","Which role should the workload use?"),
            ("name","What unique name should the workload have?"),
            ("placement","Where may it run? Choose an available configured provider."),
            ("cpus","How many vCPUs may it use?"),
            ("memory_mib","How much RAM in MiB may it use?")):
        if field not in decisions and len(questions)<2:
            questions.append({"field":field,"question":question})
    result={"goal":goal,"observed":facts,"tentative_roles":inferred,"decisions":decisions,
            "questions":questions,"status":"discussion","deployment_authorized":False}
    if questions: return result
    name=identifier(decisions["name"]); role=decisions["role"]
    cpu=decisions["cpus"]; mem=decisions["memory_mib"]
    if role not in ROLES or type(cpu) is not int or not 1<=cpu<=4 or type(mem) is not int or not 512<=mem<=8192:
        raise ValueError("Role or resource budget outside lab bounds")
    placement=decisions["placement"]
    if placement not in ("virtualbox","vmware","qemu"):
        raise ValueError("Select a supported placement")
    deps=decisions.get("dependencies",[])
    if not isinstance(deps,list) or len(deps)>10 or any(identifier(x)==name for x in deps):
        raise ValueError("Invalid dependencies")
    pkg,svc=ROLES[role]
    sls=yaml.safe_dump({name+"_package":{"pkg.installed":[{"name":pkg}]},
        name+"_service":{"service.running":[{"name":svc},{"enable":True},
            {"require":[{"pkg":name+"_package"}]}]}},sort_keys=False)
    pillar=yaml.safe_dump({"workload":{"name":name,"role":role,"placement":placement,
        "cpus":cpu,"memory_mib":mem,"dependencies":deps}},sort_keys=False)
    result.update(status="draft",sls=sls,pillar=pillar,
        validation={"bounds":"passed","capacity":"unverified","provider":"requires independent preflight"},
        topology={"node":name,"depends_on":deps},
        next="Review placement, capacity, dependencies and state before any provider or Salt action.")
    return result
