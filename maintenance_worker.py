"""Opt-in reviewed SLS maintenance. Run independently of the web process."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import time
from scheduled_policy import due_time
from state_insight import safe_name
from salt_transport import ssh_options

def load_policy(path):
    p=Path(path)
    if not p.is_absolute() or not p.is_file():
        raise ValueError("Absolute private policy required")
    if os.name=="posix" and p.stat().st_mode & 0o077:
        raise ValueError("Policy must be private")
    data=json.loads(p.read_text())
    if not isinstance(data,dict) or not (isinstance(data.get("jobs"),dict) or
                                         isinstance(data.get("targets"),dict)):
        raise ValueError("Invalid policy")
    return data

def verify_revision(config,job,policy):
    """Require an exact locally registered SLS digest before Salt runs it."""
    import re,yaml
    rule=policy.get('targets',{}).get(job['target'],{}).get(job['state'],{})
    path=Path(rule.get('sls_path',''))
    digest=rule.get('sha256','')
    if not path.is_absolute() or path.is_symlink() or not path.is_file() or not re.fullmatch('[a-f0-9]{64}',digest):
        raise ValueError('Reviewed state artifact required')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest or job['revision']!=digest:
        raise ValueError('State artifact changed')
    cfg=yaml.safe_load((Path(config)/'master').read_text()) or {}
    roots=cfg.get('file_roots',{}).get('base',[])
    expected=job['state'].replace('.','/')+'.sls'
    if not any(Path(r).is_absolute() and Path(r)/expected==path for r in roots):
        raise ValueError('State artifact is outside the configured Salt root')

def salt_states(config,target,transport,state,test,runner=subprocess.run):
    for v in (target,state):safe_name(v)
    if transport not in ("salt-ssh","salt-minion","local"):
        raise ValueError("Invalid transport")
    if transport=="local":
        cmd=["salt-call","--local","-c",str(config),"--out=json"]
        tail=["state.apply",state,"test="+str(test)]
    else:
        cmd=["salt-ssh" if transport=="salt-ssh" else "salt","-c",str(config),"--out=json"]
        if transport=="salt-ssh":cmd+=ssh_options()
        else:cmd+=["-t","30"]
        tail=["-L",target,"state.apply",state,"test="+str(test)]
    p=runner(cmd+tail,capture_output=True,text=True,stdin=subprocess.DEVNULL,timeout=3600)
    if p.returncode or len(p.stdout)>4_000_000:raise ValueError("Salt execution uncertain")
    from inventory_audit import result_value
    result=result_value(p.stdout,"local" if transport=="local" else target)
    if not isinstance(result,dict) or not result:
        raise ValueError("Empty Salt result")
    if any(not isinstance(v,dict) or v.get("result") is False or
           (not test and v.get("result") is not True) for v in result.values()):
        raise ValueError("Salt state failed")
    return result

def approved_state(job,policy):
    """Recheck the exact registered revision before each dispatch."""
    rule=policy.get('targets',{}).get(job['target'],{}).get(job['state'],{})
    if (rule.get('approved') is not True or rule.get('revision')!=job['revision'] or
        rule.get('transport')!=job['transport'] or rule.get('expires',0)<=time.time() or
        rule.get('revoked') or job.get('reboot')):
        raise ValueError('State authorization changed')
    return True

class Ledger:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=10)
        self.db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, at REAL, status TEXT, detail TEXT)")
        self.db.commit()
    def claim(self,key,now):
        with self.db:
            return self.db.execute("INSERT OR IGNORE INTO runs VALUES (?,?,'running','')",(key,now)).rowcount==1
    def finish(self,key,status,detail):
        with self.db:
            self.db.execute("UPDATE runs SET status=?,detail=? WHERE id=?",(status,detail,key))
    def close(self):self.db.close()

def tick(policy,ledger,execute,now=None):
    """Bounded window. A crash leaves a running claim for operator inspection."""
    now=time.time() if now is None else now
    outcomes=[]
    for name,job in list(policy["jobs"].items())[:100]:
        safe_name(name)
        if not isinstance(job,dict) or job.get("enabled") is not True:continue
        for field in ("target","state","revision"):safe_name(job[field])
        if job.get("approved") is not True or job.get("expires",0)<=now:continue
        if job.get("reboot",False):
            outcomes.append((name,"blocked","Separate verified reboot adapter required"));continue
        schedule=job["schedule"]
        start=float(job["start"])
        # Store the first due time in the reviewed manifest. Subsequent weekly
        # occurrences use the same timezone and DST validation as the UI.
        due=float(job["first_due"])
        if now<due:continue
        if schedule.get("kind")=="weekly":
            from datetime import datetime,timedelta
            from zoneinfo import ZoneInfo
            z=ZoneInfo(schedule["zone"]); local=datetime.fromtimestamp(now,z)
            day=local.date()-timedelta(days=(local.weekday()-schedule["weekday"])%7)
            candidate=datetime(day.year,day.month,day.day,schedule["hour"],schedule["minute"],tzinfo=z)
            due=candidate.timestamp()
            if due>now:due-=7*86400
            # Validate the exact wall time using the existing schedule resolver.
            if due_time(schedule,due-60)!=due:continue
        elif schedule.get("kind") not in ("at","delay"):
            raise ValueError("Invalid schedule")
        # Never replay a missed maintenance window after a long outage.
        if due<start or now-due>min(300,max(0,int(job.get("catchup_seconds",60)))):continue
        key=name+':'+hashlib.sha256(json.dumps([name,job["revision"],due]).encode()).hexdigest()
        if not ledger.claim(key,now):continue
        try:
            preview=execute(job,True)
            if not preview:raise ValueError("Empty preview")
            result=execute(job,False)
            repeat=execute(job,True)
            if not result or not repeat or any(v.get("changes") for v in repeat.values()):
                raise ValueError("Convergence unverified")
            ledger.finish(key,"verified","State applied and repeat preview converged")
            outcomes.append((name,"verified",""))
        except Exception as exc:
            ledger.finish(key,"outcome-unverified",type(exc).__name__)
            outcomes.append((name,"outcome-unverified",type(exc).__name__))
    return outcomes

def main():
    p=argparse.ArgumentParser()
    for k in ("policy","database","config"):p.add_argument("--"+k,required=True)
    p.add_argument("--schedules",required=True,help="Shared Orchestrator schedule database")
    p.add_argument("--once",action="store_true")
    a=p.parse_args()
    os.umask(0o077)
    ledger=Ledger(a.database)
    try:
        while True:
            policy=load_policy(a.policy)
            if a.schedules:
                from orchestrator_schedules import Schedules, executable_jobs
                schedules=Schedules(a.schedules)
                try:policy=executable_jobs(schedules,policy.get('targets',{}))
                finally:schedules.close()
            def execute(job,test):
                transport=job["transport"]
                current=load_policy(a.policy)
                approved_state(job,current)
                verify_revision(a.config,job,current)
                if transport not in ('salt-ssh','salt-minion'):
                    raise ValueError("Execution location mismatch")
                return salt_states(a.config,job["target"],transport,job["state"],test)
            for row in tick(policy,ledger,execute):print(json.dumps(row),flush=True)
            if a.once:break
            time.sleep(15)
    finally:ledger.close()
if __name__=="__main__":main()
