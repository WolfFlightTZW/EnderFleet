# State evidence, adoption and monitoring

The State evidence & adoption page reads the selected enrolled target's compiled
top and lowstate, installed packages and running services. A compiled state ID
is not proof that a package or service is currently healthy. Unmatched
observations are candidates for review and may be indirectly managed. A failed
query leaves comparison unknown. Some SLS rendering can execute custom Jinja;
only connect a master whose state tree you trust.

The draft form generates package/service SLS and a pillar fragment. Review OS
package names, service names, dependencies, ownership and relevant configuration
before committing anything. The draft does not write Git, install software,
or apply states. Register a reviewed role through the existing role workflow
before requesting test=True and a separate approved apply. Do not put secrets
or application data in a draft.

## Monitor-only foundation

The review scheduler bounds concurrent queries and allows one active query per
host. Defaults are reachability 60 seconds, service 300, drift 900 and updates
3600. Fleet, device and state overrides are validated within 30–86400 seconds.
Repeated failures back off. Expected standby targets are skipped when supplied
to the scheduler. Results contain timestamps, next due time, duration, byte
size of serialized result and error count. These bytes measure the serialized
response, not network traffic. No claim of causal attribution is made from
coincident host load.

The Monitoring page runs bounded manual batches. Persistent scheduling,
pressure sampling, jitter, event-bus subscription and production rollout are
not enabled by this page. The beacon parser accepts only enrolled IDs and
recognized event types, retaining no raw payload. Salt-SSH has no resident
minion; use bounded controller polling. Native minions can provide configured
beacons. No reactor or automatic remediation is enabled.

The policy evaluator and simulated execution test exact target/state scope,
revocation, attempt limits and verification. They do not authorize live
execution. DR requires separate backup and destination authority. Prove
scheduler load, safe state rendering and event handling in a disposable lab
before enabling continuous monitoring on operational hosts.

See [orchestration policy](orchestration-policy.md) and
[compatibility](compatibility.md) for the remaining acceptance boundaries.
