# Post-alpha proposal: unattended workflows

Operators could authorize versioned policies for exact targets, transports,
registered operations, parameters, time windows, resource limits and verification.
Read-only queries and Salt test=True previews could run within policy without
per-action clicks. Changes would require prior explicit approval of bounded
effects. Unknown identities, changed plans, expired approvals and uncertain
outcomes stop for review.

Record policy revision, operator, exact targets, timestamps, preview, execution,
postconditions and repeat convergence. Protect raw output and redact exported
evidence. Never retry an uncertain mutation before checking its outcome.
Operators must be able to revoke policy and stop future steps.

Application confirmation and external tool safety reviews are separate controls.
Unattended workflows must respect both. This is planned functionality and is
not enabled in the alpha.

## Proposed disaster recovery contract

Before an outage, an operator could approve a versioned contract for a named
workload and isolated recovery destination. The contract would identify the
loss event and independent evidence required to declare it, the permitted
replacement identity and resource limits, the exact state and backup references,
and the maximum backup age. It would specify whether a replacement may be
started and prohibit changes to the primary workload or unrelated resources.

A controller could execute the approved sequence without access to the
interface only while those conditions hold. Verify destination identity and
fresh host trust, preview the desired state, restore the checksum-verified
backup into an empty destination, and verify data counts, digest, service
health and a client query under the intended application identity. Repeat
convergence checks without reseeding or overwriting restored data. A completed
run must retain its resource identity and receipt; retries must check that
receipt and current provider state before doing anything.

Record the event, policy revision, evidence, backup age, timestamps, results and
measured recovery time. Alert through configured channels. Ambiguous loss,
unexpected targets, stale or invalid backups, changed plans, failed validation
or any action beyond the contract stops execution and escalates. Preserve the
primary and backup, and require separate authority for cutover or deletion.

This contract is planned. No unattended DR policy is installed or verified.