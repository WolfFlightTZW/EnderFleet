"""Read-only replica planning. No restore, credential or provider execution."""
import re
from datetime import datetime, timezone

def plan(policy, backup, now=None):
    now=now or datetime.now(timezone.utc)
    required={"primary","destination","revision","max_backup_age_seconds"}
    if not isinstance(policy,dict) or set(policy)!=required:
        raise ValueError("Exact replica policy required")
    for key in ("primary","destination","revision"):
        if not isinstance(policy[key],str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",policy[key]):
            raise ValueError("Invalid identity or revision")
    age_limit=policy["max_backup_age_seconds"]
    if type(age_limit) not in (int,float) or not 0<age_limit<=31536000:
        raise ValueError("Invalid backup age limit")
    blockers=[]
    if policy["primary"]==policy["destination"]: blockers.append("Destination is primary")
    if not isinstance(backup,dict): backup={}
    if not re.fullmatch(r"[0-9a-f]{64}",str(backup.get("sha256",""))):
        blockers.append("Backup checksum missing")
    if backup.get("restore_verified") is not True: blockers.append("Restore not verified")
    try:
        stamp=datetime.fromisoformat(backup["created_at"].replace("Z","+00:00"))
        if stamp.tzinfo is None: raise ValueError()
        age=(now-stamp).total_seconds()
        if age<0 or age>age_limit: blockers.append("Backup outside freshness window")
    except (KeyError,TypeError,ValueError,AttributeError):
        age=None
        blockers.append("Backup timestamp invalid")
    if backup.get("client_proof")!="verified": blockers.append("Client proof required")
    return dict(scope="isolated-replica",policy=policy,backup_age_seconds=age,
                blockers=blockers,execution_supported=False,
                steps=["Verify isolated destination and identity","Verify protected backup checksum",
                       "Review state and restore scope","Restore only after separate authorization",
                       "Verify application client and repeat state preview"])
