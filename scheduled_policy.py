"""Durable, opt-in remediation queue. Execution requires an injected scoped adapter."""
import hashlib
import json
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

MODES = ("defer", "recommended", "active immediate", "scheduled")


def due_time(spec, now):
    if not isinstance(spec, dict): raise ValueError("Schedule required")
    kind = spec.get("kind")
    if kind == "delay" and set(spec) == {"kind", "seconds"}:
        seconds = spec["seconds"]
        if type(seconds) is not int or not 1 <= seconds <= 2592000:
            raise ValueError("Delay outside bounds")
        return now + seconds
    if kind == "at" and set(spec) == {"kind", "time"}:
        dt = datetime.fromisoformat(spec["time"])
        if dt.tzinfo is None: raise ValueError("Explicit timezone required")
        if not now < dt.timestamp() <= now + 2592000: raise ValueError("Time outside bounds")
        return dt.timestamp()
    if kind == "weekly" and set(spec) == {"kind", "zone", "weekday", "hour", "minute"}:
        day, hour, minute = (spec[k] for k in ("weekday", "hour", "minute"))
        if any(type(x) is not int for x in (day,hour,minute)) or not (
                0 <= day <= 6 and 0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError("Invalid window")
        zone = ZoneInfo(spec["zone"])
        local = datetime.fromtimestamp(now, zone)
        for offset in range(9):
            date = local.date() + timedelta(days=offset)
            if date.weekday() != day: continue
            dt = datetime(date.year,date.month,date.day,hour,minute,tzinfo=zone)
            # Reject nonexistent or ambiguous wall times rather than guessing.
            if datetime.fromtimestamp(dt.timestamp(),zone).replace(tzinfo=None) != dt.replace(tzinfo=None):
                raise ValueError("Nonexistent window time")
            if dt.utcoffset() != dt.replace(fold=1).utcoffset():
                raise ValueError("Ambiguous window time")
            if dt.timestamp() > now: return dt.timestamp()
    raise ValueError("Invalid schedule")


class Queue:
    """One durable job per approved target/state/revision. Never accepts commands."""
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
          id TEXT PRIMARY KEY, target TEXT, state TEXT, revision TEXT, actor TEXT,
          due REAL, status TEXT, detail TEXT);
        CREATE TABLE IF NOT EXISTS audit (
          id TEXT, at REAL, event TEXT, detail TEXT);
        """)
        self.db.commit()

    def audit(self, ident, event, detail, now):
        self.db.execute("INSERT INTO audit VALUES (?,?,?,?)",
                        (ident,now,event,json.dumps(detail,sort_keys=True)))

    def enqueue(self, target, state, revision, actor, schedule, now=None):
        now = time.time() if now is None else now
        from state_insight import safe_name
        for value in (target,state,revision,actor): safe_name(value)
        due = due_time(schedule,now)
        ident = hashlib.sha256(json.dumps([target,state,revision]).encode()).hexdigest()
        with self.db:
            if self.db.execute("SELECT 1 FROM jobs WHERE id=? AND status IN ('queued','running')",(ident,)).fetchone():
                raise ValueError("Already queued")
            self.db.execute("INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?)",
                            (ident,target,state,revision,actor,due,"queued",""))
            self.audit(ident,"queued",{"actor":actor,"schedule":schedule},now)
        return ident

    def cancel(self, ident, actor, now=None):
        now = time.time() if now is None else now
        with self.db:
            cur=self.db.execute("UPDATE jobs SET status='cancelled' WHERE id=? AND status='queued'",(ident,))
            if cur.rowcount != 1: raise ValueError("Job is not queued")
            self.audit(ident,"cancelled",{"actor":actor},now)

    def list(self):
        return [dict(zip(("id","target","state","revision","actor","due","status","detail"),row))
                for row in self.db.execute("SELECT * FROM jobs ORDER BY due LIMIT 200")]

    def run_due(self, current, preview, apply, verify, now=None):
        """Adapters must independently reauthorize current policy and exact effects.

        A crash leaves a running job for operator review. No automatic retry.
        """
        now = time.time() if now is None else now
        rows=self.db.execute("SELECT id,target,state,revision FROM jobs WHERE status='queued' AND due<=? ORDER BY due LIMIT 10",(now,)).fetchall()
        for ident,target,state,revision in rows:
            with self.db:
                claimed=self.db.execute("UPDATE jobs SET status='running' WHERE id=? AND status='queued'",(ident,)).rowcount
            if not claimed: continue
            status="blocked"
            try:
                condition=current(target,state)
                if condition.get("revision") != revision or not condition.get("authorized") or not condition.get("available"):
                    detail="Authority, revision or availability changed"
                elif not condition.get("drift"):
                    status="skipped"; detail="Already converged"
                else:
                    plan=preview(target,state)
                    if (not isinstance(plan,dict) or plan.get("target")!=target or
                        plan.get("state")!=state or plan.get("revision")!=revision or
                        plan.get("safe") is not True):
                        detail="Preview outside approved scope"
                    elif current(target,state) != condition:
                        detail="Condition changed before apply"
                    else:
                        apply(target,state,plan)
                        status="verified" if verify(target,state) else "failed"
                        detail="Postcondition verified" if status=="verified" else "Postcondition failed"
            except Exception as exc:
                status="failed"; detail=type(exc).__name__
            with self.db:
                self.db.execute("UPDATE jobs SET status=?,detail=? WHERE id=?",(status,detail,ident))
                self.audit(ident,status,{"detail":detail},now)

    def close(self):
        self.db.close()
