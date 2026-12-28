"""Opt-in standalone read-only Salt polling. No web process or remediation required."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import re
import sqlite3
from urllib.parse import quote
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from discovery import discover
from salt_transport import ssh_options
from inventory_audit import result_value

SAFE=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.@-]{0,79}")
DEFAULTS={"reachability":60,"service":300,"file":900,"updates":3600}

def validate(policy):
    if not isinstance(policy,dict) or set(policy)-{"fleet","devices","workers"}:
        raise ValueError("Invalid monitor policy")
    workers=policy.get("workers",2)
    if type(workers) is not int or not 1<=workers<=4: raise ValueError("Invalid worker limit")
    fleet=policy.get("fleet",{})
    def intervals(x):
        if not isinstance(x,dict) or set(x)-set(DEFAULTS): raise ValueError("Invalid intervals")
        if any(type(v) is not int or not 10<=v<=86400 for v in x.values()):
            raise ValueError("Interval outside bounds")
    intervals(fleet)
    devices=policy.get("devices",{})
    if not isinstance(devices,dict) or len(devices)>100: raise ValueError("Invalid devices")
    for target,device in devices.items():
        if not SAFE.fullmatch(target) or not isinstance(device,dict) or set(device)-{"intervals","standby","states"}:
            raise ValueError("Invalid device")
        intervals(device.get("intervals",{}))
        if type(device.get("standby",False)) is not bool: raise ValueError("Invalid standby")
        states=device.get("states",{})
        if not isinstance(states,dict) or len(states)>100: raise ValueError("Invalid states")
        for name,state in states.items():
            if not SAFE.fullmatch(name) or not isinstance(state,dict): raise ValueError("Invalid state")
            kind=state.get("kind")
            if kind not in DEFAULTS or set(state)-{"kind","seconds","service","path","sha256"}:
                raise ValueError("Invalid probe")
            if type(state.get("seconds",60)) is not int or not 10<=state.get("seconds",60)<=86400:
                raise ValueError("Invalid interval")
            if kind=="service" and (not isinstance(state.get("service"),str) or not SAFE.fullmatch(state["service"])):
                raise ValueError("Invalid service")
            if kind=="file" and (not isinstance(state.get("path"),str) or
                not state["path"].startswith("/") or ".." in Path(state["path"]).parts or
                not re.fullmatch(r"[0-9a-f]{64}",state.get("sha256",""))):
                raise ValueError("Invalid file probe")
    return policy

def probe(config,target,transport,state):
    kind=state["kind"]
    fn,args={"reachability":("test.ping",[]),"service":("service.status",[state.get("service","")]),
        "file":("file.get_hash",[state.get("path",""),"form=sha256"]),
        "updates":("pkg.list_upgrades",[])}[kind]
    cmd=["salt-ssh" if transport=="salt-ssh" else "salt","-c",str(config),"--out=json"]
    if transport=="salt-ssh": cmd+=ssh_options()
    else: cmd+=["-t","10"]
    p=subprocess.run(cmd+["-L",target,fn,*args],capture_output=True,text=True,
        timeout=45,stdin=subprocess.DEVNULL)
    if p.returncode or len(p.stdout)>2_000_000: raise ValueError("Transport or output limit")
    value=result_value(p.stdout,target)
    if kind in ("service","reachability"):
        if type(value) is not bool: raise ValueError("Invalid status")
        return {"actual":value,"desired":True,"drift":not value}
    if kind=="file":
        if not isinstance(value,str) or not re.fullmatch("[0-9a-f]{64}",value):
            raise ValueError("Invalid digest")
        return {"actual":value,"desired":state["sha256"],"drift":value!=state["sha256"]}
    if not isinstance(value,dict): raise ValueError("Invalid updates")
    return {"actual_count":len(value),"desired":"review","drift":None}

class Worker:
    def __init__(self,config,db,policy,query=probe,inventory=discover):
        self.config=config; self.policy=validate(policy); self.query=query; self.inventory=inventory
        self.db=sqlite3.connect(db,timeout=10)
        self.db.execute("CREATE TABLE IF NOT EXISTS checks (target TEXT, transport TEXT, state TEXT, data TEXT, PRIMARY KEY(target,transport,state))")
        self.pool=ThreadPoolExecutor(max_workers=policy.get("workers",2))
        self.active={}
        self.cursor=0

    def snapshot(self):
        return read_checks(self.db)

    def tick(self,now=None):
        now=time.time() if now is None else now
        for key,(future,started,interval,revision) in list(self.active.items()):
            if not future.done(): continue
            try: result=future.result(); error=None
            except Exception as exc: result=None; error=type(exc).__name__
            old=self.db.execute("SELECT data FROM checks WHERE target=? AND transport=? AND state=?",key).fetchone()
            prior=json.loads(old[0]) if old else {}
            failures=min(5,prior.get("failures",0)+1) if error else 0
            due=now+min(86400,interval*(2**failures))+random.uniform(0,interval*0.1)
            row=dict(checked=started,next=due,configured_seconds=interval,failures=failures,
                     result=result,error=error,revision=revision,source="salt polling")
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO checks VALUES (?,?,?,?)",(*key,json.dumps(row)))
            del self.active[key]
        inv=self.inventory(self.config)
        targets={(t["id"],t["transport"]) for t in inv["targets"]
                 if t["id"] not in inv.get("duplicates",[])}
        limit=self.policy.get("workers",2)
        devices=list(self.policy.get("devices",{}).items())
        if devices:
            offset=self.cursor % len(devices)
            devices=devices[offset:]+devices[:offset]
            self.cursor+=1
        for target,device in devices:
            matches=[t for t in targets if t[0]==target]
            if len(matches)!=1 or device.get("standby"): continue
            _,transport=matches[0]
            states=list({"reachability":{"kind":"reachability"},**device.get("states",{})}.items())
            states.sort(key=lambda pair: self._due(target,transport,pair[0]))
            for name,state in states:
                key=(target,transport,name)
                if len(self.active)>=limit or any(k[0]==target for k in self.active): continue
                interval=state.get("seconds",device.get("intervals",{}).get(state["kind"],
                    self.policy.get("fleet",{}).get(state["kind"],DEFAULTS[state["kind"]])))
                revision=hashlib.sha256(json.dumps(state,sort_keys=True).encode()).hexdigest()
                old=self.db.execute("SELECT data FROM checks WHERE target=? AND transport=? AND state=?",key).fetchone()
                prior=json.loads(old[0]) if old else {}
                if prior.get("revision")==revision and prior.get("next",0)>now: continue
                self.active[key]=(self.pool.submit(self.query,self.config,target,transport,state),now,interval,revision)

    def _due(self,target,transport,state):
        row=self.db.execute("SELECT data FROM checks WHERE target=? AND transport=? AND state=?",
                            (target,transport,state)).fetchone()
        return json.loads(row[0]).get("next",0) if row else 0

    def close(self):
        self.pool.shutdown(wait=True)
        self.tick_collect_only()
        self.db.close()

    def tick_collect_only(self):
        # Finish writes without scheduling further work.
        original=self.inventory
        self.inventory=lambda _:{"targets":[]}
        try: self.tick()
        finally: self.inventory=original

def main():
    p=argparse.ArgumentParser()
    for name in ("config","policy","database"): p.add_argument("--"+name,required=True)
    p.add_argument("--once",action="store_true")
    p.add_argument("--beacon-socket")
    a=p.parse_args()
    policy=json.loads(Path(a.policy).read_text())
    os.umask(0o077)
    worker=Worker(a.config,a.database,policy)
    bus=None
    try:
        if a.beacon_socket:
            import salt.utils.event
            bus=salt.utils.event.get_event("master",sock_dir=a.beacon_socket,listen=True)
        while True:
            if bus:
                for _ in range(100):
                    e=bus.get_event(wait=0,full=True,no_block=True)
                    if not e: break
                    record_beacon(worker.db,e.get("tag"),e.get("data"),set(policy.get("devices",{})))
            worker.tick()
            if a.once: break
            time.sleep(2)
    except KeyboardInterrupt: pass
    finally:
        if bus: bus.destroy()
        worker.close()

def read_checks(db):
    now=time.time()
    return [dict(target=t,transport=x,state=s,**(row:=json.loads(d)),
                 stale=now>row["next"]) for t,x,s,d in db.execute(
        "SELECT target,transport,state,data FROM checks LIMIT 10000")]

def record_beacon(db,tag,data,allowed):
    from beacon_policy import event_record
    if not isinstance(data,dict): return False
    event=event_record(tag,allowed,time.time())
    if not event: return False
    db.execute("CREATE TABLE IF NOT EXISTS events (target TEXT, at REAL, data TEXT)")
    with db:
        db.execute("INSERT INTO events VALUES (?,?,?)",(event["target"],event["checked"],json.dumps(event)))
        db.execute("DELETE FROM events WHERE rowid NOT IN (SELECT rowid FROM events ORDER BY at DESC LIMIT 1000)")
    return True

def persisted(database):
    path=Path(database).resolve()
    if not path.is_file(): return []
    db=sqlite3.connect("file:"+quote(str(path))+"?mode=ro",uri=True,timeout=2)
    try: return read_checks(db)
    finally: db.close()

if __name__=="__main__": main()
