# Development update · provider lifecycle, recovery and monitoring

This is an incremental community preview after v0.2.0-alpha. The tagged
release remains unchanged. Run the regression suite in an isolated environment
before evaluating any live integration.

## Provider lifecycle and recovery

The existing opt-in provider routes expose scoped plans and lifecycle controls.
The isolated libvirt test verified deployment, same-identity reconciliation,
Salt file/service convergence, independent HTTP checksum and drift repair.
Saved-state networking failed in that test. A separate cold start retained
identity and restored the client checksum. Workstation lifecycle proof covered
one clone; guest enrollment and role verification remain open. Docker and
several provider failure paths have fixture coverage only.

Recovery records and replica/controller plans are metadata and review tools.
They do not establish portable cross-provider restoration, automatic failover
or controller migration. Keep primary data intact and verify independent
backups and client results in a separately authorized lab.

## Monitoring and remediation

Run the optional read-only worker separately from the web process using the
[monitoring guide](background-monitoring.md). Stored results remain available
when the browser is closed. The authenticated diagnostics page checks one
enrolled target and service. Journal output may be sensitive.

An isolated Salt fixture verified a native service beacon, fixed-target
reactor preview, scoped file/service repair and a zero-change repeat.
Scheduled execution and policy decisions were tested with trusted fixture
adapters. The portable web app does not run a live automatic remediation
worker or reactor. No automatic actions are enabled by default.

## Site federation

The [site federation design](site-federation.md) records bounded physical
two-site syndic evidence and the distinction between sampled event forwarding
and full receipt delivery. The operational dashboard showed separate child
cards and enforced scoped queries. Portable site provisioning and Designer
deployment into a selected subfleet remain independently unverified.
Small Kubernetes/K3s worker and workload acceptance is also planned. Start
with a bounded Fedora or CentOS Stream guest, and verify node management
separately from workload health and restart behavior. Other distribution
coverage is a community testing opportunity. No compatibility is inferred
from an installer image alone.

See the [compatibility matrix](compatibility.md) for limits. Please share
sanitized provider versions, expected and actual results, and repeat evidence
through the issue templates.
