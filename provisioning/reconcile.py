"""Read-only provider reconciliation. Never builds, starts or destroys."""
import time
from provisioning.adapter import classify

def reconcile_guest(provider, guest, salt_probe=None, role_preview=None):
    start=time.monotonic()
    obs=provider.call("inspect",guest)
    result=dict(observation=obs,action="inspect-only",phases=[],healthy=False)
    result["phases"].append(dict(phase="provider",elapsed_seconds=round(time.monotonic()-start,3)))
    if obs.get("state")!="running":
        result["status"]=classify(obs)
    elif not obs.get("uuid"):
        result["status"]="identity-unverified"
    elif obs.get("actual_cpus")!=guest["cpus"] or obs.get("actual_memory_mib")!=guest["memory_mib"]:
        result["status"]="drifted"
    else:
        result["status"]="provider-matches"
        if salt_probe:
            t=time.monotonic(); result["salt"]=salt_probe()
            result["phases"].append(dict(phase="salt",elapsed_seconds=round(time.monotonic()-t,3)))
            if result["salt"] is not True: result["status"]="salt-unverified"
            elif role_preview:
                t=time.monotonic(); result["preview"]=role_preview()
                result["phases"].append(dict(phase="preview",elapsed_seconds=round(time.monotonic()-t,3)))
                result["status"]="review-preview"
    result["elapsed_seconds"]=round(time.monotonic()-start,3)
    return result
