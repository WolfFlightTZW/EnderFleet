# Bounded weighted routing acceptance

An isolated Salt-SSH lab used one HAProxy and two Nginx backends with
3:1 weights. The first verified rebuild took 99.4 seconds from replacement
start to HTTP verification. A later run recorded 73.57 seconds to its
post-rebuild sample. These timings describe different runs, not a
guaranteed recovery objective.

The first run returned 60/20 requests when healthy, 80/0 with one backend
stopped, and 60/20 after service recovery and after rebuilding the backend
with a new disk and SSH identity. Correlated logs matched those samples.
Salt repeat previews converged. A later run returned 58/22 immediately
after rebuild. Its continuous probe evidence was not collected successfully.
The subsequent bidirectional regression below collected continuous evidence.

## Bidirectional regression

The continuous probe recorded 9,283 requests over 20m39s. Of these, 9,275
returned the correct content, four connections failed and four HTTP 200
responses returned the default Nginx page during initialization.

| Steady phase | A | B |
| --- | ---: | ---: |
| Healthy | 750 | 250 |
| B removed | 1000 | 0 |
| B rebuilt | 750 | 250 |
| A removed | 0 | 1000 |
| A rebuilt | 750 | 250 |

Both backends rejoined after replacement of their disposable disks and
identities. Create-to-rejoin took 110.79 seconds for B and 50.72 seconds
for A. These observations do not establish uninterrupted correct-content
availability. The single load balancer remains a single point of failure.
At the time of this run, Kubernetes workload and worker recovery acceptance
remained unverified. See [reviewed guest acceptance](reviewed-guest-acceptance.md)
for subsequent bounded K3s tests.

## Content-aware readiness follow-up

An isolated repeat used an HTTP readiness marker checked by the load
balancer, bounded retries and redispatch. The continuous probe recorded
9,687 requests, including 9,685 correct responses (6,321 A and 3,364 B)
and two connection failures. No wrong-content responses were observed.
All five 1,000-request steady phases passed at 750/250, 1000/0, 750/250,
0/1000 and 750/250. Both disposable backend replacements rejoined.
The stopped lab root was removed after identity verification.

The remaining failures mean uninterrupted availability was not demonstrated.
The single balancer remains a single point of failure.

## Independent repeat

A further continuous bidirectional run recorded 8,458 unique requests over
1,108.16 seconds. Of these, 8,456 returned correct content and two connections
failed. All five 1,000-request steady phases again returned 750/250, 1000/0,
750/250, 0/1000 and 750/250. Both disposable backends were replaced and rejoined.
The owned lab was removed after shutdown. This was a provider and Salt-SSH
acceptance run. The two errors still prevent an uninterrupted-availability claim.

## Reviewed orchestration route

A separate isolated test exercised the authenticated application review/apply
and lifecycle routes with a registered QEMU adapter. A load balancer and two
backends were provisioned with reviewed Salt states. Each backend was
independently stopped, destroyed, recreated with a fresh identity and rejoined.
The independent HTTP probe recorded 1,268 correct responses over 357.49 seconds
in this bounded run. Stable phases observed 75/25, 100/0, 75/25, 0/100 and
75/25. Repeat Salt previews converged, and the owned guests and isolated switch
were removed. This application-route test used an isolated authenticated test
client, not the operational dashboard. It does not establish uninterrupted
availability or load-balancer redundancy.
