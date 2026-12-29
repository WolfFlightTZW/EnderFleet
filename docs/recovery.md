# Recovery findings

A disposable Debian PostgreSQL replacement exercise recovered three synthetic
records from a protected controller archive. The original disk was preserved.
The first fresh-image preview failed because the Salt thin runtime lacked
the PostgreSQL Python module. A guarded PostgreSQL client-based role was
reviewed and previewed before apply. The restricted application query and
digest matched; the service was enabled and active. Final previews had zero
changes and the provider retained the replacement identity on repeat.

Measured loss-to-health was 31m 16s including troubleshooting and approval
waits. Repeat reconciliation took about 18s. These measurements belong to
that lab only. Production routing, real clients and failback were untested.
The archive covers its backup point, so later writes would be lost.

For each system, test an isolated replica on another host from versioned
states and protected backups. Audit packages, configuration, accounts,
network rules, application permissions, data and secret references. Record
revision, date, scope, identities, service and client checks, RTO, RPO and
gaps. Repeat after material changes. Backups and healthy services alone do
not prove recovery.

For encrypted Omarchy replacements, include the
[unattended boot policy](scoped-providers.md#unattended-guest-boot-readiness)
in recovery acceptance. Verify a cold boot, SSH/Salt reachability and actual
workload health with a protected human recovery path available. This guest
scenario remains unverified.

A future readiness display could distinguish never tested, partial, failed,
stale, verified replica and verified full failover independently of health.
The review branch provides a read-only evidence display. Full failover validation remains unimplemented.

## Demo sequence

Show the isolated scope and backup point, the failed dependency preview,
the corrected guarded role, reviewed apply, restored query and zero-change
repeat. Label waits and limitations. Use synthetic evidence and omit private
paths, keys, addresses and credentials from recordings.
