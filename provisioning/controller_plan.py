"""Validate controller recovery metadata without opening secrets or changing authority."""
import re
from datetime import datetime, timezone

REQUIRED={"revision","created_at","config_digest","protected_backup_digest",
          "secret_reference_count","identity_reference","isolated","connectivity_verified",
          "client_verified","authorities"}

def plan(manifest, now=None):
    if not isinstance(manifest,dict) or set(manifest)!=REQUIRED:
        raise ValueError("Exact controller recovery manifest required")
    for key in ("revision","identity_reference"):
        if not isinstance(manifest[key],str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",manifest[key]):
            raise ValueError("Invalid reference")
    for key in ("config_digest","protected_backup_digest"):
        if not isinstance(manifest[key],str) or not re.fullmatch(r"[0-9a-f]{64}",manifest[key]):
            raise ValueError("Invalid checksum")
    if type(manifest["secret_reference_count"]) is not int or manifest["secret_reference_count"]<0:
        raise ValueError("Invalid reference count")
    try:
        stamp=datetime.fromisoformat(manifest["created_at"].replace("Z","+00:00"))
        if stamp.tzinfo is None or stamp>(now or datetime.now(timezone.utc)): raise ValueError()
    except (ValueError,TypeError,AttributeError):
        raise ValueError("Invalid backup timestamp") from None
    authorities=manifest["authorities"]
    if type(authorities) is not int or authorities<0: raise ValueError("Invalid authority count")
    blockers=[]
    if manifest["isolated"] is not True: blockers.append("Isolated destination required")
    if manifest["connectivity_verified"] is not True: blockers.append("Connectivity proof required")
    if manifest["client_verified"] is not True: blockers.append("Client proof required")
    if authorities!=1: blockers.append("Exactly one authoritative controller required")
    return dict(scope="controller-recovery-review",blockers=blockers,execution_supported=False,
                steps=["Verify protected backup and references in isolation",
                       "Check authentication and synthetic target connectivity",
                       "Review client proof and single-authority transition",
                       "Approve any production cutover separately"])
