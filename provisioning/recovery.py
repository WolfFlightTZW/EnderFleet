"""Read-only recovery classification and approval plan. No provider mutations."""
from dataclasses import dataclass
from typing import Optional

def classify_recovery(desired, observed, enrolled_uuid=None, salt_ok=None, drift=None):
    if not observed or observed.get("state") is None:
        return "unknown"
    state=observed["state"]
    if desired.get("lifecycle") not in ("running","standby"): return "policy-unknown"
    if desired.get("lifecycle")=="standby":
        return "standby" if state in ("absent","stopped") else "review"
    if state=="absent":
        return "lost" if enrolled_uuid else "declared"
    if state=="stopped":
        return "recoverable-stopped"
    if state!="running":
        return "transition"
    if not observed.get("uuid") or not enrolled_uuid:
        return "identity-unverified"
    if observed["uuid"]!=enrolled_uuid:
        return "identity-mismatch"
    if salt_ok is False:
        return "unreachable"
    if drift is True:
        return "drifted"
    return "healthy" if salt_ok is True and drift is False else "unverified"

def recovery_plan(guest, observed, enrolled_uuid, backup=None):
    status=classify_recovery(guest,observed,enrolled_uuid)
    blockers=[]
    if status!="lost": blockers.append("Provider loss not verified")
    if not enrolled_uuid: blockers.append("No previously verified UUID")
    if not backup or not backup.get("sha256") or not backup.get("restore_verified"):
        blockers.append("Verified restorable backup required")
    if not observed or not (observed.get("provider_ready") is True or
                            observed.get("vagrant") and observed.get("virtualbox")):
        blockers.append("Provider unavailable")
    if not observed or observed.get("sha256")!=guest.get("sha256"):
        blockers.append("Image checksum unavailable or changed")
    if observed and observed.get("project_exists"):
        blockers.append("Existing project requires manual inspection")
    return dict(status=status,previous_uuid=enrolled_uuid,blockers=blockers,
        action="review-replacement" if status=="lost" else "inspect",
        steps=["Confirm scoped provider loss and backup checksum",
               "Create replacement only after separate approval",
               "Review new host fingerprint via trusted provider console",
               "Approve isolated roster key rotation",
               "Preview role, approve apply and restore synthetic backup",
               "Verify client query, Salt ping and zero-change preview"],
        destructive=False)
