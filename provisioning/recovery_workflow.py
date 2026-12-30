"""Candidate-only recovery state machine. No live adapters are registered.

Adapters must independently verify evidence, enforce exact targets and never
replace existing resources. Persist receipts in protected controller storage.
"""
import hashlib
import json
import re
import time
from pathlib import Path
from provisioning.recovery import recovery_plan
from provisioning.enrollment import fingerprint

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def verified_archive(path, expected):
    if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected):
        raise ValueError("Invalid archive checksum")
    data=Path(path).read_bytes()
    if not data.startswith(b"PGDMP") or hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError("Controller archive checksum or format mismatch")
    return data

def prepare(policy, observation, archive_path, backup):
    data=verified_archive(archive_path,backup["sha256"])
    stable={k:observation.get(k) for k in ("state","uuid","vagrant","virtualbox","provider_ready","sha256","project_exists","inventory_verified","matching_guests")} if observation else None
    p=recovery_plan(policy,stable,policy.get("original_uuid"),backup)
    if not observation or observation.get("inventory_verified") is not True or observation.get("matching_guests")!=0:
        p["blockers"].append("Authoritative unique provider absence required")
    if not backup.get("application_digest") or not isinstance(backup.get("row_count"),int):
        p["blockers"].append("Verified application contract required")
    if not policy.get("original_uuid"): p["blockers"].append("Original identity missing")
    if observation and (observation.get("uuid") or observation.get("project_exists")):
        p["blockers"].append("Existing identity or project requires inspection")
    if observation:
        if observation.get("cpu",0)<policy.get("cpus",1): p["blockers"].append("Insufficient CPU")
        if observation.get("free_memory_mib",0)<policy.get("memory_mib",1024)+1024: p["blockers"].append("Insufficient memory")
        if observation.get("free_disk_gib",0)<policy.get("disk_gib",40)+5: p["blockers"].append("Insufficient disk")
        if not observation.get("registered"): p["blockers"].append("Image not registered")
    p.update(target=policy["target"],original_uuid=policy.get("original_uuid"),
             archive_sha256=backup["sha256"],archive_bytes=len(data),
             image_sha256=policy["sha256"],role=policy["role"])
    # Volatile capacity readings are revalidated separately, not identity.
    p["plan_digest"]=digest(p)
    return p

def execute(policy, archive_path, backup, provider, salt, approvals, receipt=None, clock=time.monotonic):
    """Advance one approved phase. Receipt must come from trusted durable storage.

    The caller persists returned receipts before asking for the next approval.
    Adapters must independently verify UUIDs and host keys. No deletion exists.
    """
    start=clock(); phases=[]; receipt=dict(receipt or {})
    def phase(name,fn):
        t=clock()
        try:
            result=fn()
            phases.append(dict(phase=name,seconds=round(clock()-t,3),result=result))
            return result
        except Exception as exc:
            phases.append(dict(phase=name,seconds=round(clock()-t,3),error=type(exc).__name__))
            raise
    def result(state,**kw):
        return dict(state=state,receipt=receipt,phases=phases,seconds=round(clock()-start,3),**kw)
    try:
        data=verified_archive(archive_path,backup["sha256"])
        binding=digest(dict(policy=policy,archive=backup["sha256"]))
        if receipt and receipt.get("binding")!=binding: raise ValueError("Receipt scope changed")
        if not receipt:
            obs=phase("provider-inspect",lambda:provider.inspect(policy))
            plan=prepare(policy,obs,archive_path,backup)
            if plan["blockers"] or plan["status"]!="lost": return result("blocked",plan=plan)
            if approvals.get("replace")!=plan["plan_digest"]: return result("awaiting-replacement",plan=plan)
            fresh=provider.inspect(policy)
            if prepare(policy,fresh,archive_path,backup)["plan_digest"]!=plan["plan_digest"]: raise ValueError("Provider observation changed")
            # A real adapter must durably journal intent before creating.
            new=phase("create",lambda:provider.create(policy,plan))
            uid=new.get("uuid")
            if not uid or uid==policy["original_uuid"] or new.get("state")!="running":
                raise ValueError("Replacement identity invalid")
            receipt.update(binding=binding,uuid=uid,previous_uuid=policy["original_uuid"],stage="created")
            return result("replacement-created")
        uid=receipt["uuid"]
        obs=phase("provider-inspect",lambda:provider.inspect(policy))
        if obs.get("state")!="running" or obs.get("uuid")!=uid or uid==policy["original_uuid"]:
            raise ValueError("Replacement identity changed")
        if receipt["stage"]=="created":
            evidence=phase("trusted-console",lambda:provider.host_identity(policy,uid))
            if evidence.get("uuid")!=uid: raise ValueError("Console UUID mismatch")
            fp=fingerprint(evidence["public_key"])
            token=digest(dict(binding=binding,uuid=uid,fingerprint=fp,previous=policy["original_uuid"]))
            if approvals.get("enroll")!=token: return result("awaiting-enrollment",approval_digest=token,fingerprint=fp)
            phase("enroll",lambda:salt.enroll(policy,uid,evidence["public_key"],fp))
            receipt.update(stage="enrolled",fingerprint=fp)
            return result("enrolled")
        if receipt["stage"]=="enrolled":
            if phase("ping",lambda:salt.ping(policy,uid)) is not True: raise ValueError("Salt ping failed")
            preview=phase("role-preview",lambda:salt.preview(policy,uid))
            if not preview.get("valid"): raise ValueError("Invalid role preview")
            token=digest(dict(binding=binding,uuid=uid,preview=preview.get("fingerprint",preview)))
            if approvals.get("apply")!=token: return result("awaiting-apply",approval_digest=token,preview=preview)
            phase("role-apply",lambda:salt.apply(policy,uid,preview))
            receipt.update(stage="applied")
            return result("role-applied")
        if receipt["stage"]=="applied":
            token=digest(dict(binding=binding,uuid=uid,archive=backup["sha256"],action="restore"))
            if approvals.get("restore")!=token: return result("awaiting-restore",approval_digest=token)
            # Adapter must refuse an existing destination and verify checksum before restore.
            restored=phase("restore",lambda:salt.restore(policy,uid,data,backup["sha256"]))
            if not restored.get("verified"): raise ValueError("Restore failed; inspect before retry")
            receipt.update(stage="restored")
            return result("restored")
        if receipt["stage"]=="restored":
            preview=phase("post-restore-preview",lambda:salt.post_preview(policy,uid))
            if not preview.get("valid"): raise ValueError("Post-restore contract unsafe")
            if preview.get("changes"):
                token=digest(dict(binding=binding,uuid=uid,post=preview.get("fingerprint",preview)))
                if approvals.get("post")!=token: return result("awaiting-post-restore",approval_digest=token,preview=preview)
                phase("post-restore-apply",lambda:salt.post_apply(policy,uid,preview))
            receipt.update(stage="post-restored")
            return result("post-restored")
        if receipt["stage"]=="post-restored":
            post=phase("post-restore-convergence",lambda:salt.post_preview(policy,uid))
            if not post.get("valid") or post.get("changes")!=0: raise ValueError("Post-restore contract did not converge")
            health=phase("application-verify",lambda:salt.verify(policy,uid))
            if not health.get("healthy") or health.get("digest")!=backup.get("application_digest") or health.get("row_count")!=backup.get("row_count"):
                raise ValueError("Application verification failed")
            preview=phase("convergence",lambda:salt.preview(policy,uid))
            if not preview.get("valid") or preview.get("changes")!=0: raise ValueError("State did not converge")
            receipt.update(stage="complete")
            return result("complete")
        if receipt["stage"]=="complete": return result("complete")
        raise ValueError("Unknown recovery stage")
    except (ValueError,PermissionError,OSError,RuntimeError,KeyError) as exc:
        return result("blocked-or-failed",error=str(exc))
