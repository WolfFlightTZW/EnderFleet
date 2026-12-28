# Phase 3 orchestration authorization

Status: design only. No automatic remediation or disaster recovery is enabled
by this design. Policies would be versioned and reviewed before activation.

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
This queue is planned and is not enabled in this alpha.

Validated event-condition-action templates may cover service, file and package
states. User-defined Salt checks and reactors require explicit review and
bounded effects. Never execute arbitrary event payloads as commands. Live
automatic and scheduled remediation require isolated acceptance before use.
