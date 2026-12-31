"""Shared reviewed schedule records for UI, Designer handoff and worker."""
import hashlib
import json
import sqlite3
import time
import uuid
from maintenance_schedule import build_plan
from state_insight import safe_name

class Schedules:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=10)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS schedules (
          id TEXT PRIMARY KEY, version INTEGER, record TEXT, enabled INTEGER);
        CREATE TABLE IF NOT EXISTS schedule_audit (
          id TEXT, at REAL, event TEXT, version INTEGER);
        """)
    def list(self):
        return [dict(id=i,version=v,enabled=bool(e),**json.loads(r))
                for i,v,r,e in self.db.execute("SELECT * FROM schedules ORDER BY id")]
    def save(self,plan,actor,ident=None,version=None):
        safe_name(actor)
        ident=ident or "s"+uuid.uuid4().hex
        safe_name(ident)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.db.execute("SELECT version FROM schedules WHERE id=?",(ident,)).fetchone()
            if row and row[0]!=version or not row and version is not None:
                raise ValueError("Schedule changed; review again")
            v=row[0]+1 if row else 1
            record=dict(plan,created=plan.get("created",time.time()))
            self.db.execute("INSERT OR REPLACE INTO schedules VALUES (?,?,?,1)",(ident,v,json.dumps(record)))
            self.db.execute("INSERT INTO schedule_audit VALUES (?,?,?,?)",(ident,time.time(),"saved",v))
        return ident
    def cancel(self,ident,version):
        safe_name(ident)
        with self.db:
            cur=self.db.execute("UPDATE schedules SET enabled=0,version=version+1 WHERE id=? AND version=? AND enabled=1",(ident,version))
            if cur.rowcount!=1:raise ValueError("Schedule changed")
            self.db.execute("INSERT INTO schedule_audit VALUES (?,?,?,?)",(ident,time.time(),"cancelled",version+1))
    def close(self):self.db.close()

def executable_jobs(store,registry,now=None):
    """Only still-registered exact state revisions may enter the worker."""
    now=time.time() if now is None else now
    jobs={}
    for row in store.list():
        rule=registry.get(row["target"],{}).get(row["state"],{})
        if not row["enabled"] or rule.get("revision")!=row["revision"] or not rule.get("approved"):
            continue
        if rule.get("expires",0)<=now or row["reboot"]:continue
        if row["mode"]!="controller":continue
        jobs[row["id"]+"-v"+str(row["version"])]=dict(target=row["target"],state=row["state"],
            revision=row["revision"],transport=rule["transport"],approved=True,enabled=True,
            expires=rule["expires"],schedule=row["schedule"],start=row["created"],
            first_due=row["due"],reboot=False,catchup_seconds=rule.get("catchup_seconds",60))
    return {"jobs":jobs}
