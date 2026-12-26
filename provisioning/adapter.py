"""Portable provider observation and planning helpers. No execution adapter."""
import re

def load_inventory(data):
    if not isinstance(data, dict):
        raise ValueError("Invalid infrastructure inventory")
    providers, guests = data.get("providers", {}), data.get("guests", {})
    if not isinstance(providers, dict) or not isinstance(guests, dict):
        raise ValueError("Invalid infrastructure mappings")
    names, ports, projects = set(), set(), set()
    for key, guest in guests.items():
        if not re.fullmatch(r"[a-z][a-z0-9-]{1,47}", key):
            raise ValueError("Invalid guest ID")
        if guest["provider"] not in providers:
            raise ValueError("Unknown provider")
        for field, seen in (("vm_name", names), ("ssh_port", ports), ("project", projects)):
            if guest[field] in seen:
                raise ValueError("Duplicate provider identity")
            seen.add(guest[field])
    return data

def capabilities(observation):
    if not observation or not observation.get("provider_available"):
        return []
    return {"absent":["deploy"], "stopped":["start"], "running":["inspect","preview-role"]}.get(observation.get("state"), [])

def classify(observation, salt_ok=None, drift=None):
    if not observation:
        return "unknown"
    state = observation.get("state")
    if state == "absent": return "declared"
    if state == "stopped": return "standby"
    if state != "running": return "transition"
    if salt_ok is False or drift is True: return "degraded"
    if salt_ok is True and drift is False: return "healthy"
    return "unverified"
