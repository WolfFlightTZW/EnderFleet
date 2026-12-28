"""Bounded persistent-volume observations. No cleanup authority."""
import re
import time

PERSISTENT = {"ext2","ext3","ext4","btrfs","xfs","zfs","f2fs","ntfs","vfat","apfs","ufs"}
EXCLUDED = ("/proc", "/sys", "/dev", "/run", "/mnt/wsl", "/usr/lib/wsl", "/usr/src", "/init")

def normalize_linux(raw, selected=()):
    if not isinstance(raw, dict) or len(raw)>4096:
        raise ValueError("Invalid disk usage result")
    rows=[]; seen=set()
    for mount, item in sorted(raw.items(), key=lambda x:(len(str(x[0])),str(x[0]))):
        if not isinstance(mount,str) or not isinstance(item,dict): continue
        fs=item.get("filesystem")
        if not isinstance(fs,str) or not fs.startswith(("/dev/", "UUID=", "ZFS=")): continue
        if any(mount==p or mount.startswith(p+"/") for p in EXCLUDED) and mount not in selected: continue
        if mount.startswith(("/var/lib/docker/", "/var/lib/containers/")) and mount not in selected: continue
        if fs in seen: continue
        try:
            used=int(item["used"])*1024; free=int(item["available"])*1024
            if min(used,free)<0: continue
            pct=float(str(item["capacity"]).rstrip("%"))
            if not 0<=pct<=100: continue
        except (ValueError,TypeError,KeyError): continue
        seen.add(fs)
        rows.append({"identity":fs,"mount":mount,"used_bytes":used,"free_bytes":free,
                     "total_bytes":used+free,"utilization_percent":pct,"inodes":None})
    return rows[:100]

def normalize_windows(raw):
    if isinstance(raw,dict): raw=[raw]
    if not isinstance(raw,list) or len(raw)>100: raise ValueError("Invalid volume result")
    rows=[]
    for v in raw:
        if not isinstance(v,dict) or not v.get("UniqueId") or not v.get("DriveLetter"): continue
        try:
            total=int(v["Size"]); free=int(v["SizeRemaining"])
            if total<=0 or not 0<=free<=total: continue
        except (ValueError,TypeError,KeyError): continue
        rows.append({"identity":str(v["UniqueId"])[:200],"mount":str(v["DriveLetter"])+":",
            "total_bytes":total,"free_bytes":free,"used_bytes":total-free,
            "utilization_percent":round(100*(total-free)/total,1),"inodes":None})
    return rows

def classify(percent, previous="normal", warning=85, critical=95, hysteresis=3):
    if not 0<warning<critical<=100 or not 0<=hysteresis<warning: raise ValueError("Invalid thresholds")
    if percent>=critical: return "critical"
    if previous=="critical" and percent>=critical-hysteresis: return "critical"
    if percent>=warning: return "warning"
    if previous in ("warning","critical") and percent>=warning-hysteresis: return "warning"
    return "normal"

def observation(rows, transport, now=None):
    return {"checked":time.time() if now is None else now,"transport":transport,"volumes":rows,
            "coverage":"Persistent volumes only; inode counts unavailable","actions":"notify only"}
