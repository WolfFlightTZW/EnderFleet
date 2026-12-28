# Recovery verification records

Set ENDERFLEET_DR_RECORDS to an operator-protected JSON file containing a list
of verification records. Open Recovery evidence after signing in. The view
validates records and distinguishes never tested, partial, failed, stale,
verified replica and verified failover. It does not run a restore.

Each record needs target, revision, scope, result, tested_at (timezone-aware
ISO timestamp), recovery_seconds, backup_age_seconds, client_proof and
backup_sha256. Scope is partial, replica or full-failover. Result is passed,
failed or incomplete. A pass requires verified client proof. Records older
than 30 days are displayed as stale. Keep sensitive backups, credentials and
raw output outside Git and outside this file. A checksum alone does not prove
that a backup can be restored.

## Review a recovery

Use an isolated replica and a verified protected backup. Review target identity,
backup age, data and access policy before any restore. Verify the application
as its intended client, then repeat the desired-state preview to check
convergence. Record the actual elapsed time and revision. A replica test does
not establish production cutover or independent-volume attachment.

## Upgrade from v0.1

Keep the v0.1 checkout and protected authentication/configuration backups.
Evaluate this branch in a separate environment first. New provider actions
are opt-in through an operator-owned configuration. Review
[Vagrant lab](vagrant-lab.md) and the acceptance matrix before enabling them.
No migration or automatic restore runs at startup.