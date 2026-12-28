"""Bounded Salt return summaries for operator-visible remediation diagnostics."""
def summarize_return(target, state, revision, raw=None, jid=None, retcode=None,
                     stdout=None, stderr=None, timed_out=False, redact=None):
    # Raw output can contain secrets. Preserve details only in the protected
    # Salt job store; expose bounded status and explicitly supplied safe output.
    out=dict(target=target,state=state,revision=revision,jid=jid,retcode=retcode,
             status="timeout" if timed_out else "unexpected-return", states=[])
    if timed_out: return out
    if isinstance(raw,dict) and raw and all(isinstance(v,dict) and "result" in v for v in raw.values()):
        out["status"]="failed" if any(v["result"] is False for v in raw.values()) else (
            "preview" if any(v["result"] is None for v in raw.values()) else "returned")
        for key,v in list(raw.items())[:100]:
            out["states"].append(dict(id=str(v.get("__id__",key))[:120],
                result=v["result"] if type(v["result"]) is bool or v["result"] is None else "unknown",
                changed=bool(v.get("changes")),comment_present=bool(v.get("comment")),
                **({"comment":str(redact(v.get("comment","")))[:2000],
                    "changes":redact(v.get("changes",{}))} if redact else {})))
    # The caller must redact and authorize output before supplying it.
    for key,value in (("stdout",stdout),("stderr",stderr)):
        if value is not None and redact: out[key]=str(redact(value))[:2000]
    return out


def save_evidence(directory, record):
    """Append a protected, bounded summary; never overwrite earlier attempts."""
    import json
    import os
    from pathlib import Path
    from datetime import datetime, timezone
    root=Path(directory)
    if not root.is_dir() or root.is_symlink(): raise ValueError("Protected evidence directory required")
    path=root/"remediation.jsonl"
    data=json.dumps(dict(at=datetime.now(timezone.utc).isoformat(),**record),sort_keys=True)
    if len(data)>16000: raise ValueError("Evidence exceeds limit")
    fd=os.open(path,os.O_WRONLY|os.O_APPEND|os.O_CREAT|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"a",encoding="utf-8") as f:
        f.write(data+"\n")


def recent_evidence(directory, target):
    import json
    from pathlib import Path
    root=Path(directory)
    path=root/"remediation.jsonl"
    if root.is_symlink() or path.is_symlink() or not path.is_file(): return []
    with path.open("rb") as f:
        f.seek(max(0,path.stat().st_size-256000))
        lines=f.read(256000).decode("utf-8",errors="replace").splitlines()
    result=[]
    for line in lines:
        try:
            row=json.loads(line)
            if isinstance(row,dict) and row.get("target")==target: result.append(row)
        except ValueError: pass
    return result[-30:]
