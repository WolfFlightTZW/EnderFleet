"""Generate reviewed Salt beacon configuration for explicitly named lab services.

No event payload is executable. The reactor example only writes a bounded event
record. Installation and application are separate operator-reviewed Salt steps.
"""
import re
import yaml

def beacon_spec(services, interval=60):
    if (not isinstance(services,list) or not 1<=len(services)<=20 or
        any(not isinstance(s,str) or not re.fullmatch(r"[A-Za-z0-9_.@-]{1,80}",s) for s in services)
        or len(set(services))!=len(services) or type(interval) is not int or not 30<=interval<=86400):
        raise ValueError("Invalid service list or interval")
    return {"beacons":{"service":[{"services":{s:{"onchangeonly":True} for s in services}},
                                 {"interval":interval},{"disable_during_state_run":True}]}}

def beacon_state(services, interval=60):
    config=yaml.safe_dump(beacon_spec(services,interval),sort_keys=False)
    from salt_ownership import annotate
    config,_=annotate(config,"beacon_policy:beacon_state","yaml")
    return yaml.safe_dump({"ef-managed-service-beacons":{"file.managed":[
        {"name":"/etc/salt/minion.d/enderfleet-service-beacons.conf"},
        {"contents":config},{"mode":"0640"},{"user":"root"},{"group":"root"}]}},sort_keys=False)

def event_record(tag, allowed, now):
    # Tags are hints. No command, filename, identity or service is taken from payloads.
    if not isinstance(tag,str): return None
    parts=tag.split("/")
    if len(parts)<4 or parts[:2]!=["salt","beacon"] or parts[2] not in allowed: return None
    kind=parts[3].split("_")[0]
    if kind not in ("service","inotify","pkg"): return None
    return dict(target=parts[2],kind=kind,checked=now,action="notify")
