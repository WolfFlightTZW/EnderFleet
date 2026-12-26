"""Merge exact pillar declarations and enrolled transports."""
from provisioning.adapter import classify, capabilities

def reconcile(managed, guests, observations=None, declared_hosts=()):
    observations=observations or {}
    rows={k:dict(id=k,transports=[],lifecycle=None,actions=[]) for k in declared_hosts}
    for t in managed:
        row=rows.setdefault(t["id"],dict(id=t["id"],transports=[],lifecycle=None,actions=[]))
        if t["transport"] not in row["transports"]: row["transports"].append(t["transport"])
    for key,g in guests.items():
        salt_id=g.get("salt_id",key)
        row=rows.pop(salt_id,None) if salt_id!=key else rows.get(key)
        if salt_id!=key and key in rows: raise ValueError("Ambiguous guest identity")
        if row is None: row=dict(transports=[])
        obs=observations.get(key)
        row.update(id=key,lifecycle=dict(provider=g["provider"],role=g["role"],
                   salt_id=salt_id,status=classify(obs) if obs else "not-inspected"),
                   actions=["inspect-provider"]+[a for a in capabilities(obs) if a!="inspect"])
        rows[key]=row
    return [rows[k] for k in sorted(rows)]
