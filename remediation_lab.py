"""Bounded remediation contract for reviewed adapters; no default live executor."""
from dataclasses import dataclass
import time

MODES=("defer","recommended","active immediate","scheduled")

def decide(policy, target, state, revision, now=None):
    now=time.time() if now is None else now
    denied={"mode":"defer","authorized":False,"reason":"Missing or invalid authority"}
    if not isinstance(policy,dict) or policy.get("revoked"): return denied
    rule=policy.get("targets",{}).get(target,{}).get(state)
    if not isinstance(rule,dict) or rule.get("revoked") or rule.get("revision")!=revision:
        return denied
    mode=rule.get("mode")
    if mode not in MODES: return denied
    if mode in ("active immediate","scheduled"):
        if not rule.get("approval") or rule.get("expires",0)<=now or rule.get("action") not in (
                "restore-file","restart-service","restore-schedule","install-package"):
            return denied
        if type(rule.get("attempts")) is not int or not 1<=rule["attempts"]<=3:
            return denied
    return dict(mode=mode,authorized=mode in ("active immediate","scheduled"),
                reason="Exact target and state policy",rule=rule)

def reconcile(policy, target, state, revision, observe, preview, apply, verify, audit, now=None):
    """Adapters are trusted, fixed-scope functions. Event payloads never supply commands."""
    decision=decide(policy,target,state,revision,now)
    evidence=dict(target=target,state=state,revision=revision,mode=decision["mode"],attempts=0)
    condition=observe(target,state)
    evidence["condition"]=condition
    if not isinstance(condition,dict) or condition.get("known") is not True:
        evidence["result"]="unknown"
    elif not condition.get("drift"):
        evidence["result"]="converged"
    elif decision["mode"]=="defer":
        evidence["result"]="logged"
    else:
        plan=preview(target,state)
        evidence["preview"]=plan
        rule=decision.get("rule",{})
        if (not isinstance(plan,dict) or plan.get("target")!=target or plan.get("state")!=state
            or plan.get("revision")!=revision or plan.get("safe") is not True
            or plan.get("action")!=rule.get("action")):
            evidence["result"]="blocked"
        elif decision["mode"]=="recommended":
            evidence["result"]="recommendation"
        elif decision["mode"]=="scheduled":
            evidence["result"]="queue-required"
        else:
            evidence["result"]="failed"
            for _ in range(rule["attempts"]):
                if not decide(policy,target,state,revision,now)["authorized"]: break
                if observe(target,state)!=condition: break
                evidence["attempts"]+=1
                try:
                    apply(target,state,plan)
                    if verify(target,state):
                        evidence["result"]="verified"; break
                except Exception as exc:
                    evidence["error_type"]=type(exc).__name__
                    # Unknown outcome: do not retry a potentially completed operation.
                    evidence["result"]="outcome-unverified"; break
    audit(evidence)
    return evidence
