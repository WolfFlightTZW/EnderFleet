# Discover an existing Salt environment

Open **Discover existing** from the fleet page. Select an enrolled Salt-SSH
roster target or accepted native minion, then collect observations. The
request runs fixed read-only Salt functions for grains, packages, running
services and listening TCP ports. Results include a UTC timestamp and errors.
The interface omits listening addresses, process arguments, key material and
pillar values. Access is limited to the authenticated local operator.

## Interpreting results

A package is evidence of installation, not necessarily an active workload.
Suggestions show the evidence and a conservative confidence level. The draft review checklist lists observed package names and services to verify; it is not executable SLS. They are
review prompts, never automatic adoption. A package-only suggestion is low confidence and does not establish a running workload. A named running service is separate evidence and still does not establish ownership. A service may be installed but
stopped, run under a custom unit, or share an OS/network namespace with
another endpoint. Confirm ownership, configuration, dependencies, data and
secret references before proposing a state. Unknown or unreachable targets
remain unknown. Review any proposed state outside this view, register it
explicitly for the intended target, then use the reviewed-role preview and
separate apply approval. Recheck convergence afterward.

## Transport and trust

The configured Salt master file and roster determine discovery. Accepted
minion key filenames identify enrolled native minions. Duplicate IDs are
ambiguous and cannot be audited. No keys are accepted by this view.
Salt-SSH uses strict host-key checking and public-key authentication. If a
non-default known-hosts file is required, set
`ENDERFLEET_SSH_KNOWN_HOSTS` to its absolute, operator-controlled path
(without spaces). Verify the host fingerprint independently before adding it.
Set `ENDERFLEET_SALT_SSH_SUDO=1` only when the existing roster and account
are already authorized for noninteractive sudo. These settings do not grant
privileges. Standalone Salt-SSH does not require a running master daemon.

## Prototype limits

This review prototype collects one target at a time. It does not infer
configuration completeness, distinguish namespaces from hosts, discover
application data or secrets, or generate an executable state automatically.
The package display is capped at 200 entries. Listening ports are omitted unless an operator sets `ENDERFLEET_AUDIT_TCP_PORTS` to a comma-separated allowlist. Shared network namespaces can expose listeners belonging to other workloads, so a port alone does not establish ownership.
Only Salt transports are supported. Port metadata and package names may
still be sensitive. Do not share results without review. No automatic
remediation or new trust enrollment is performed.
See [independent acceptance](discovery-acceptance.md) for measured evidence and limitations.
