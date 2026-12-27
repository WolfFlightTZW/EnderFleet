# v0.1.0-alpha pre-release notes

EnderFleet is a Northern Wolf Digital project. This is an early evaluation
candidate. It is not production-ready.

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
- Local readiness checks and synthetic provider/recovery planning fixtures.

## Verified scope

A fresh Windows 11 laptop with Ubuntu 24.04 WSL2 and Salt 3008.7 ran the
candidate independently of a production controller. Native minion and Salt-SSH
endpoints were separately configured within one isolated distro. Both passed
actual EF ping and grains. An authenticated synthetic state preview and apply
succeeded, followed by a zero-change repeat preview. This does not establish
separate-host, provider execution or full command parity. See
[compatibility](compatibility.md) for boundaries.

## Limits and feedback

The operational walkthrough contains additional lab integrations. This candidate
does not deploy VMs, run arbitrary shell commands, manage Windows via SSH, or
perform automated disaster recovery. A ping does not prove application health.
The Flask development server is loopback-only and is not a production service.
Protect controller credentials and review all Salt state content and permissions.
Do not expose the interface through a public proxy.

Please submit sanitized [coverage feedback](coverage-testing.md) for other
controller operating systems, separate hosts, transports, idempotence and
recovery. Include versions, expected and actual results, and reproduction steps.
The project is licensed under Apache License 2.0. See LICENSE and NOTICE.