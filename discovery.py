"""Read-only discovery. Never return key material or accept keys."""
import json
import re
import subprocess
from pathlib import Path
import yaml

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")

def discover(config_dir):
    root = Path(config_dir).expanduser()
    result = {"targets": [], "warnings": [], "master": False}
    master = root / "master"
    if not master.is_file():
        result["warnings"].append("Master configuration unavailable")
        return result
    try:
        cfg = yaml.safe_load(master.read_text()) or {}
        result["master"] = bool(cfg.get("interface") or cfg.get("publish_port"))
        roster = Path(cfg.get("roster_file", str(root / "roster"))).expanduser()
        if roster.is_file():
            rows = yaml.safe_load(roster.read_text()) or {}
            for name, row in rows.items():
                if isinstance(name,str) and ID.fullmatch(name) and isinstance(row,dict):
                    result["targets"].append({"id": name, "transport": "salt-ssh"})
                else:
                    result["warnings"].append("Unsupported roster entry omitted")
        else:
            result["warnings"].append("Roster unavailable")
        pki = Path(cfg.get("pki_dir", "/etc/salt/pki/master")) / "minions"
        if pki.is_dir():
            for p in pki.iterdir():
                if p.is_file() and ID.fullmatch(p.name):
                    result["targets"].append({"id": p.name, "transport": "salt-minion"})
        else:
            result["warnings"].append("Accepted minion key directory unavailable")
    except (OSError, ValueError, TypeError, yaml.YAMLError, AttributeError):
        result["warnings"].append("Configuration could not be read")
    ids = [t["id"] for t in result["targets"]]
    result["duplicates"] = sorted({i for i in ids if ids.count(i) > 1})
    return result

def ping(config_dir, target, transport):
    if not isinstance(target,str) or not ID.fullmatch(target):
        raise ValueError("Invalid target")
    inventory = discover(config_dir)
    if {"id": target, "transport": transport} not in inventory["targets"]:
        raise ValueError("Unknown target")
    if transport == "salt-ssh":
        cmd = ["salt-ssh", "-c", str(config_dir), "--out=json",
               "--ssh-option=BatchMode=yes", "--ssh-option=StrictHostKeyChecking=yes",
               "-L", target, "test.ping"]
    else:
        cmd = ["salt", "-c", str(config_dir), "--out=json", "-t", "10", "-L", target, "test.ping"]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=40, stdin=subprocess.DEVNULL)
    try:
        ok = json.loads(p.stdout).get(target) is True
    except (ValueError, AttributeError):
        ok = False
    return {"reachable": ok, "returncode": p.returncode, "transport": transport}