# Monitoring and remediation increment

The optional polling worker stores bounded read-only observations independently
of browser refresh. Configure its policy and database explicitly. The UI reads
stored evidence. Expected standby targets are skipped. See
[background monitoring](background-monitoring.md).

The scheduled queue and scoped policy contracts support defer, recommended,
active immediate and scheduled decisions. Execution requires a separately
installed, authorized scoped adapter. The default application does not enable
automatic remediation. Beacon templates emit notification hints and never
execute event payloads. Service diagnostics query only enrolled targets.

Private lab acceptance demonstrated bounded service and file recovery and
native beacon observations in isolated scopes. These observations do not
establish universal event delivery or production readiness. Portable tests
exercise scheduling, policy boundaries, diagnostics and observation storage
with synthetic inputs. Actual fleet rollout, native reactor execution across
sites and reboot persistence require independent verification.

Provider lifecycle and recovery coverage remains as described in the
[compatibility matrix](compatibility.md). Continuous availability during
backend replacement and Kubernetes worker recovery remain unverified.
