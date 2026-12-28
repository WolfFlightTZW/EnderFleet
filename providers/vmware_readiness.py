"""Read-only version-aware VMware/Vagrant prerequisite assessment."""
import re
import subprocess

def assess(facts):
    version=str(facts.get("workstation_version",""))
    utility=str(facts.get("utility_version",""))
    plugin=str(facts.get("plugin_version",""))
    blockers=[]
    if not facts.get("vmrun"): blockers.append("Workstation vmrun unavailable")
    if not plugin: blockers.append("Vagrant VMware Desktop plugin missing")
    if not utility or not facts.get("utility_service"):
        blockers.append("Vagrant VMware Utility service unavailable")
    # Known detection issue is a risk indicator, not proof of failure.
    risk=bool(re.match(r"(?:26(?:\.|H)|2[7-9]\.)",version,re.I) and
              (not utility or utility=="1.0.24"))
    return {"ready":not blockers,"blockers":blockers,"version_detection_risk":risk,
            "note":"Verify utility installation and service; version alone does not prove compatibility."}
