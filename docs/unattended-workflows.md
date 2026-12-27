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
