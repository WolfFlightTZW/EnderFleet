"""Scoped policy decisions and bounded execution with injected operations."""
import hashlib
import json
import time

MODES={"notify":0,"preview":1,"automatic":2}

def evaluate(policy,target,state,operation="remediate",groups=(),now=None):
    now=time.time() if now is None else now
    deny={"mode":"notify","allowed":False,"reason":"No explicit authorization"}
    if not isinstance(policy,dict) or policy.get("revoked") or not policy.get("revision"):
        return deny
    if operation not in ("remediate","dr"): return deny
    if operation=="dr":
        rule=policy.get("dr",{}).get(target)
        if not isinstance(rule,dict) or rule.get("revoked") or not rule.get("backup_sha256") or not rule.get("destination"):
            return deny
        rules=[rule]
    else:
        rules=[policy.get("fleet",{"mode":"notify"})]
        rules += [policy.get("groups",{}).get(g,{}) for g in groups]
        rules += [policy.get("devices",{}).get(target,{})]
        rules += [policy.get("states",{}).get(target,{}).get(state,{})]
    rules=[r for r in rules if r]
    if not rules or any(not isinstance(r,dict) or r.get("mode") not in MODES for r in rules):
        return deny
    # Restrictive explicit rules win. Fleet default is a fallback, not a veto.
    specific=rules[1:] if len(rules)>1 and operation!="dr" else rules
    mode=min((r["mode"] for r in specific),key=MODES.get)
    chosen=[r for r in specific if r["mode"]==mode]
    if len({json.dumps(r,sort_keys=True) for r in chosen})>1: return deny
    rule=chosen[0]
    if mode=="automatic":
        if (not rule.get("approval") or rule.get("expires",0)<=now or
            target not in rule.get("targets",[]) or state not in rule.get("states",[]) or
            not isinstance(rule.get("max_attempts"),int) or not 1<=rule["max_attempts"]<=3):
            return deny
    return {"mode":mode,"allowed":mode=="automatic","reason":"Scoped policy",
            "revision":policy["revision"],"rule":rule}

def simulate(policy,target,state,preview,apply,verify,groups=(),now=None):
    """Fixture-only orchestration. Callers inject isolated adapters; no live executor."""
    decision=evaluate(policy,target,state,groups=groups,now=now)
    evidence={"target":target,"state":state,"decision":decision,"attempts":0}
    if not decision["allowed"]: return evidence
    plan=preview(target,state)
    evidence["preview"]=plan
    if not isinstance(plan,dict) or plan.get("target")!=target or plan.get("state")!=state or not plan.get("safe"):
        evidence["stopped"]="Preview outside approved scope"; return evidence
    for _ in range(decision["rule"]["max_attempts"]):
        if not evaluate(policy,target,state,groups=groups,now=now)["allowed"]: break
        evidence["attempts"]+=1
        apply(target,state,plan)
        if verify(target,state):
            evidence["verified"]=True; return evidence
    evidence["verified"]=False
    return evidence
