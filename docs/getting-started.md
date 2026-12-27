# Getting started

## New to Salt

A master sends commands to accepted minions. Salt-SSH instead connects using
SSH and an existing roster. Grains describe a machine, pillars provide targeted
configuration, and states describe desired resources. Start with a disposable
node. Install Python and Salt using the official Salt installation guide, then
follow the README setup. Run test.ping first. Review a registered state with
test=True before approving application. Repeat the preview to check convergence.
Keep a backup and review a corrective state for rollback.

## Already using Salt

Select the existing configuration with ENDERFLEET_SALT_CONFIG. Ensure the
controller can read its roster and accepted minion IDs. Configure CLI access
and existing trust independently. Add only reviewed SLS names to the
operator-owned role registry described in [reviewed roles](reviewed-roles.md).
No keys are accepted automatically. See [compatibility](compatibility.md) for
limits. Use readiness and discovery to diagnose missing configuration.
