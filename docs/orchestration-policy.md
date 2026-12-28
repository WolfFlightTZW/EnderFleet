# Phase 3 orchestration authorization

Status: policy design with isolated fixture acceptance and an opt-in
read-only worker. No automatic remediation or disaster recovery is enabled
by the portable web application. Policies require review before activation.

## Authority and precedence

A fleet default supplies the initial mode. Device and grain-group rules can
narrow or explicitly authorize a device scope. Individual package, service,
file or other state rules take precedence over broader permissions. An operator
may authorize a whole device or select particular states. A restrictive
state rule wins over a broad automatic rule. Conflicting rules at the same
specificity fail closed and require review. Unknown targets and missing policy
also fail closed.

Modes are **notify only**, **preview and request**, and **automatic within
preapproved scope**. Automatic mode requires a versioned approval specifying
exact targets, allowed states and effects, retry limits, time windows and
postconditions. A failed check does not imply permission to change anything.

## Examples

- Fleet default notifies. A reviewed web group may preview service drift.
- A single synthetic device may automatically restore a specified managed
  file. Its package installation state remains preview-and-request.
- A broad device authorization cannot override an explicit deny for a
  credential file. Conflicting group rules require operator review.

Record the actor, policy revision, event, resolved target and state, preview,
actual changes, verification, retry count and escalation. Show revocation and
stop controls. Revalidate scope and policy before every action. Never silently
switch targets or expand a retry into another operation.

## Disaster recovery

DR needs a separate per-workload authorization. Specify the replica destination,
freshness and checksum of the protected backup, new identity enrollment, exact
restore effects, resource and retry limits, and application/client verification.
Alert and stop on ambiguous identity, stale backup or out-of-scope effects.
An ordinary connection failure must never trigger destructive recovery.
Production cutover, failover, deletion and primary modification require separate
authority. Preserve the primary and its data.

## Acceptance criteria

Test policy precedence and revocation with synthetic events. Prove that
restricted states cannot run under a broader rule, conflicting rules fail
closed, expired backups block recovery and retries remain bounded. Demonstrate
isolated restore and client verification without touching the primary.

## Next policy increment

The proposed dispositions are defer, recommended, active immediate and
scheduled. Scheduled work needs explicit approval of an absolute time,
relative delay or recurring maintenance window, a timezone, and a durable
visible cancellable queue. At execution, recheck the fresh condition, state
revision, approval, revocation and workload constraints. Skip resolved drift.
The queue prototype supports these times for review. Live execution remains
disabled in this alpha.

Validated event-condition-action templates may cover service, file and package
states. User-defined Salt checks and reactors require explicit review and
bounded effects. Never execute arbitrary event payloads as commands. Live
automatic and scheduled remediation require isolated acceptance before use.

## Queue prototype

The authenticated Scheduled policy page can queue or cancel exact scopes from
an operator-owned manifest and private SQLite queue. Set
`ENDERFLEET_SCHEDULE_DB` to an absolute protected path and
`ENDERFLEET_SCHEDULE_POLICY` to a private JSON file. Each
`target -> state -> {mode, revision, expires}` entry must explicitly use
`scheduled`. The page accepts delays, timezone-aware absolute times and weekly windows. Ambiguous or nonexistent
local times fail closed. Execution is disabled in the web app. The injected
fixture executor rechecks revision, authority, availability, drift, preview
scope and postconditions. A crash leaves a running record for review.
A persistent worker, policy revocation integration, event subscriptions and
live Salt remediation require separate acceptance.

## Scoped remediation contract

`remediation_lab.reconcile` exercises defer, recommended, active immediate
and scheduled dispositions with injected trusted adapters. The fixture proves
that only the exact approved target/state/revision can change, and repeats
converged without another write. It is a contract test, not a running reactor.
A live adapter must bind approval to exact effects, recheck current authority,
respect maintenance and standby, verify postconditions and record an audit.

## Beacon configuration review

The State policy page shows an exact-target policy decision and can draft a
Salt file.managed state for native service beacons. The generated file
monitors only the selected services, emits on change and disables during
state runs. Review paths, permissions, existing beacon configuration and
Salt version before registering or applying it. Salt-SSH uses bounded
controller polling instead. No beacon is installed by this page.

The example reactor maps a fixed event to a fixed target and test=True state
preview. It ignores event payload commands. It is an example, not enabled
by default. Review the master event mapping and permissions independently.
See https://docs.saltproject.io/en/latest/ref/beacons/all/salt.beacons.service.html
and https://docs.saltproject.io/en/latest/topics/reactor/ .

## Isolated acceptance and diagnostics

See [native fixture acceptance](native-orchestration-acceptance.md) for actual
beacon, reactor, scoped repair and scheduled-worker results. The authenticated
Service diagnostics page checks an enrolled target's service status and a
bounded journal excerpt. It does not enable a live worker or reactor.
Protected evidence summaries can retain failed and follow-up attempts.
See [site federation](site-federation.md) for future syndic work.
