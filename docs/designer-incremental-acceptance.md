# Bounded Designer acceptance

The reviewed VirtualBox route used a Packer-built Debian 13.8 box with
Vagrant 2.4.9 and VirtualBox 7.2.24. A separate authenticated EF application
session reviewed and provisioned a disposable guest with 1 vCPU, 1 GiB RAM
and a 40 GiB disk. Salt-SSH applied the Nginx package and service states.
An independent HTTP request returned the packaged welcome page. The
provider configuration showed NAT and loopback-only SSH forwarding, with
no public HTTP forwarding. No external WAN probe was performed.

The guest appeared only in its selected subfleet and passed Salt-SSH ping.
The repeated state preview had no changes. A second conversation selected
the same enrolled device and proposed installing jq. The reviewed Salt
apply passed an independent jq check, the HTTP service remained available,
and repeat preview had zero changes. No second guest was created.
Standby and resume were verified, followed by exact disposable removal and
inventory restoration.

## Scope and limitations

The base guest used a previously verified typed provider plan. The incremental
request used a local advisor and the controller's explicit, catalog-validated
single-package interpretation. The controller bound the reviewed state.
Earlier conversational attempts omitted requested service states or produced
incomplete plans. This is a bounded result, not proof of reliable arbitrary
natural-language builds. A packaged welcome page satisfies this basic test.
Explicit custom content or firewall rules need their own reviewed states.

The existing Docker lab is a fixed isolated fixture. General Docker and
Kubernetes deployment from Designer has not been verified or registered.
The tested sites had no reachable Docker or Kubernetes endpoint in the
read-only checks. Existing-device changes require an explicitly registered
target and reviewable Salt policy. Local bootstrap pins the host key from
the verified loopback forwarding rule, which is trust on first use.

## Follow-up acceptance boundaries

A staged authenticated local-advisor exchange produced a reviewed web guest.
The default page served HTTP, the repeated Salt preview had no changes, and
the owned guest was stopped and removed. This establishes a bounded staged
workflow with a registered image and state policy. It does not establish
canonical deployment readiness or general advisor correctness.

In a separate isolated container test, the advisor proposed an image alias
as the response body despite an explicit requested literal. The controller
preserved the operator's text before review. An authorized test peer received
that exact response and an unattached peer could not connect. Reconciliation,
standby/start and removal passed. An isolated network does not establish
membership of an arbitrary existing fleet. Fleet-only access needs separate
verified membership and ingress enforcement.

Advisor recommendations, controller corrections and actual deployment
results are separate evidence. Optional suggestions do not become mandatory
requirements without operator selection.
