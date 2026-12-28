"""Local DR verification records. No restore or provider actions are performed."""
from datetime import datetime, timezone
import json
import re
from pathlib import Path

FIELDS={"target","revision","scope","result","tested_at","recovery_seconds",
        "backup_age_seconds","client_proof","backup_sha256"}

def validate(record):
    if not isinstance(record,dict) or set(record)!=FIELDS:
        raise ValueError("Exact DR evidence fields required")
    for key in ("target","revision"):
        if not isinstance(record[key],str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",record[key]):
            raise ValueError("Invalid identity or revision")
    if record["scope"] not in ("partial","replica","full-failover"):
        raise ValueError("Invalid recovery scope")
    if record["result"] not in ("passed","failed","incomplete"):
        raise ValueError("Invalid result")
    try:
        stamp=datetime.fromisoformat(record["tested_at"].replace("Z","+00:00"))
        if stamp.tzinfo is None or stamp>datetime.now(timezone.utc): raise ValueError()
    except (ValueError,AttributeError,TypeError): raise ValueError("UTC timestamp required")
    for key in ("recovery_seconds","backup_age_seconds"):
        if type(record[key]) not in (int,float) or not 0<=record[key]<=315360000:
            raise ValueError("Invalid duration")
    if record["client_proof"] not in ("verified","failed","not-tested"):
        raise ValueError("Invalid client proof")
    if record["result"]=="passed" and record["client_proof"]!="verified":
        raise ValueError("Passing recovery requires client verification")
    if not isinstance(record["backup_sha256"],str) or not re.fullmatch("[0-9a-f]{64}",record["backup_sha256"]):
        raise ValueError("Invalid backup digest")
    return dict(record)

def readiness(record, max_age_seconds, now=None):
    if not record: return "never-tested"
    r=validate(record)
    if r["result"]!="passed": return r["result"]
    stamp=datetime.fromisoformat(r["tested_at"].replace("Z","+00:00"))
    age=((now or datetime.now(timezone.utc))-stamp).total_seconds()
    if age>max_age_seconds: return "stale"
    return {"partial":"partial","replica":"verified-replica","full-failover":"verified-failover"}[r["scope"]]

def read_records(path):
    p=Path(path)
    if not p.exists(): return []
    data=json.loads(p.read_text())
    if not isinstance(data,list): raise ValueError("Invalid DR record store")
    return [validate(r) for r in data]