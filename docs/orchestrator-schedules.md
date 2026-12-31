# Reviewed maintenance schedules

The optional Orchestrator schedule registry records reviewed state revisions,
scope, timezone, execution mode, next due time and cancellation. The controller
worker reads the same records as the UI. It rechecks the private target policy
and exact SLS digest before preview, apply and repeat preview. A successful
repeat must show no changes. Runs are claimed in a durable ledger so a crash
does not silently repeat an uncertain action. Missed windows expire without
late execution.

Configure absolute owner-only paths with `ENDERFLEET_ORCHESTRATOR_DB`,
`ENDERFLEET_ORCHESTRATOR_RUNS` and `ENDERFLEET_ORCHESTRATOR_POLICY`. The policy
contains a `targets` mapping from enrolled target to state to an approved
revision, SHA256, absolute `sls_path`, transport and expiry timestamp.
The state must reside under the configured Salt master file root. Run
`maintenance_worker.py --policy POLICY --database RUNS --config SALT_CONFIG
--schedules SCHEDULES` independently of the web process under the operator's
service manager. Without the worker, saved schedules do not execute. Protect
the policy, databases and Salt credentials with operating-system permissions.

The implemented execution mode is controller-dispatched. Cron prerequisite
discovery and scoped Salt cron state compilation are available for review, but
resident execution is not enabled. Reboots require a separate verified
transaction and boot adapter and are currently rejected by this interface.
Existing schedules and unrelated cron entries are not changed. See the tests
for expired windows, duplicate claims, changed authorization and cancellation.
