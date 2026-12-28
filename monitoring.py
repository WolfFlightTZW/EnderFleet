"""Bounded opt-in read-only monitoring. No remediation is dispatched here."""
import json
import os
from pathlib import Path
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from state_insight import effective_policy, next_check, salt_read, DEFAULTS

FUNCTIONS={"reachability":"test.ping","service":"service.get_running",
           "drift":"state.show_lowstate","updates":"pkg.list_upgrades"}

class Monitor:
    def __init__(self, query=salt_read, clock=time.time, workers=4, per_host=1):
        if not 1<=workers<=8 or per_host!=1: raise ValueError("Invalid concurrency bounds")
        self.query,self.clock=query,clock
        self.pool=ThreadPoolExecutor(max_workers=workers)
        self.capacity=workers
        self.lock=threading.Lock()
        self.active=set()
        self.results={}
        self.policy={}
        self.enabled=False
        self.stop_event=threading.Event()

    def tick(self, config, targets, policy=None, standby=()):
        policy=policy or {}
        now=self.clock()
        for target in targets:
            name,transport=target["id"],target["transport"]
            if name in standby: continue
            for kind,fn in FUNCTIONS.items():
                p=effective_policy(policy.get("fleet"),policy.get("devices",{}).get(name),
                                   policy.get("states",{}).get(kind))
                key=(name,transport,kind)
                with self.lock:
                    old=self.results.get(key,{})
                    if len(self.active)>=self.capacity or any(k[0]==name for k in self.active):
                        continue
                    if old.get("next",0)>now: continue
                    self.active.add(key)
                    self.pool.submit(self._check,config,key,fn,p)

    def _check(self,config,key,fn,policy):
        started=self.clock()
        mono=time.monotonic()
        error=None
        size=0
        try:
            value=self.query(config,key[0],key[1],fn)
            size=len(json.dumps(value,default=str).encode())
            if size>2_000_000: raise ValueError("Result exceeds limit")
            # Store a bounded summary, not package names or raw state data.
            summary={"type":type(value).__name__,"count":len(value) if isinstance(value,(list,dict)) else None}
        except Exception as exc:
            error=type(exc).__name__
            summary=None
        duration=round(time.monotonic()-mono,3)
        with self.lock:
            previous=self.results.get(key,{})
            failures=min(5,previous.get("failures",0)+1) if error else 0
            self.results[key]=dict(checked=started,next=next_check(started,key[2],policy,failures),
                error=error,summary=summary,duration_seconds=duration,result_bytes=size,
                failures=failures,source="controller polling",configured_seconds=policy[key[2]])
            self.active.discard(key)

    def snapshot(self):
        with self.lock:
            now=self.clock()
            return [dict(target=k[0],transport=k[1],kind=k[2],**v,
                stale=now>v["next"]) for k,v in self.results.items()]

    def close(self):
        self.pool.shutdown(wait=True)

def beacon_event(tag, data, allowed, now=None):
    # Only accept an exact enrolled target and supported beacon event type.
    # Never retain raw event payloads or treat events as authorization.
    if not isinstance(tag,str) or not isinstance(data,dict): return None
    parts=tag.split("/")
    if len(parts)<4 or parts[:2]!=["salt","beacon"] or parts[2] not in allowed:
        return None
    kind=parts[3].split("_")[0]
    if kind not in ("service","inotify","pkg"): return None
    return dict(target=parts[2],kind=kind,checked=now or time.time(),source="beacon",
                remediation="notify")
