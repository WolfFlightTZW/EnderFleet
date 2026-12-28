# v0.2.0-alpha · community development preview

EnderFleet is a Northern Wolf Digital project. This is a community development
alpha. It is not production-ready.

## Walkthrough

[EnderFleet | The Salt-Powered Infrastructure Control Plane | Alpha Walkthrough](https://youtu.be/FjkAcJFRxOc)
shows the advanced development lab. Its provider and recovery integrations
extend beyond the portable candidate described below.

## Included

- Local authenticated web entry point with first-run administrator setup.
- Discovery of configured Salt-SSH roster entries and accepted native minion
  IDs, explicit ping, bounded read-only Salt queries and grain selection.
- Operator-registered native-minion SLS preview and explicit single-use apply
  approval. Review the target, state and raw result before approval.
- Read-only state discovery, adoption drafts and bounded manual monitoring.
- Opt-in lab provider controls, recovery evidence and metadata-only planning.
- Conversational design drafts and a scoped policy evaluator.
- See the compatibility matrix for live, fixture and planned coverage.

## Earlier clean-room baseline

A fresh Windows 11 laptop with Ubuntu 24.04 WSL2 and Salt 3008.7 ran the
candidate independently of a production controller. Native minion and Salt-SSH
endpoints were separately configured within one isolated distro. Both passed
actual EF ping and grains. An authenticated synthetic state preview and apply
succeeded, followed by a zero-change repeat preview. This baseline does not establish
separate-host, provider execution or full command parity. See
[compatibility](compatibility.md) for boundaries.

## Limits and feedback

The operational walkthrough contains additional lab integrations. Provider execution requires an explicitly configured lab. This release does
not provide unrestricted shell execution, Windows SSH management, automatic
remediation or production disaster recovery. A ping does not prove application health.
The Flask development server is loopback-only and is not a production service.
Protect controller credentials and review all Salt state content and permissions.
Do not expose the interface through a public proxy.

Please submit sanitized [coverage feedback](coverage-testing.md) for other
controller operating systems, separate hosts, transports, idempotence and
recovery. Include versions, expected and actual results, and reproduction steps.
The project is licensed under Apache License 2.0. See LICENSE and NOTICE.

## v0.2 community alpha · capability boundaries

| Track | Live scope | Fixture / partial / planned |
|---|---|---|
| Discovery and adoption | Independent Ubuntu WSL lab: native and SSH ping, grains, reviewed synthetic role apply and zero-change repeat | Read-only application observations and draft-only adoption; role ownership remains uncertain |
| Providers | Isolated libvirt/KVM: EF deploy, Salt-SSH file/service, HTTP checksum, drift repair, repeat and detach. Workstation: EF start/reconcile/standby/resume on one clone | VMware first-boot UUID assignment fix is fixture-tested; portable guest enrollment and role proof remain open. Saved-state KVM networking failed; a separate cold start retained identity. Vagrant resume and application acceptance remain incomplete. Docker lifecycle is fixture-tested |
| Monitoring and orchestration | No continuous operational rollout in this portable build | Bounded manual polling, beacon parsing and policy evaluation are fixture-tested. No live automatic or scheduled remediation or reactor is enabled. Storage classification is read-only |
| Designer and recovery | Separate lab archive restore and client verification were performed with operational tooling | Conversational draft and metadata-only recovery planning are fixture-tested. No portable restore, failover or controller migration has been proven. Diagram editor and deployment from conversation remain planned |

Puppy cold-boot SSH and Salt-SSH passed on a private disposable image. Native
Salt 3008.6 also passed an experimental reconnect and file repeat. Puppy is
outside the Salt supported-platform matrix. Salt and Python versions matter
for the SSH thin runtime and URL handling. Verify the exact combination before
use. Vagrant's VMware Utility detection on newer Workstation versions remains
unverified. No registry aliases or downgrades are recommended.

These results describe bounded labs, not certification. Other OSes, provider
versions, Windows guests, ARM hardware, Kubernetes, Kaggle integration and
cross-provider migration need independent tests. Please contribute sanitized
version, reproduction, failure and repeat evidence.
