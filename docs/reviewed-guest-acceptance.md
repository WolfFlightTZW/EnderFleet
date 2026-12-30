# Reviewed guest acceptance

An isolated authenticated application route reviewed a new guest specification,
verified the base image and provider capacity, and dispatched the exact compiled
Salt state after explicit approval. The guest used a fresh SSH host key pinned
before Salt-SSH enrollment. A synthetic web service returned the expected
content over an independent HTTP check. The repeat state preview had no changes.
The owned guest and its disposable disk were then removed.

This proves one QEMU/KVM new-guest route with a verified Linux cloud image.
It does not establish arbitrary image, workload, firewall or provider support.
An absent provider registration or unverified image must block deployment.
An attempted VirtualBox route stalled during guest boot before SSH or Salt
became available. Its exact disposable identity was verified before poweroff
and cleanup. Existing VMs were preserved. VirtualBox new-guest acceptance
remains unverified.

The isolated test used a reviewed operator action. Advisor output alone never
authorizes deployment. Provider preview before creation cannot prove a remote
Salt preview on a guest that does not yet exist. The state is previewed after
verified enrollment and before apply.

## Additional isolated lifecycle and workload checks

An additional reviewed Debian 13 guest ran Apache. A synthetic managed
file was deliberately changed and removed, then restored from reviewed state.
Its SHA-256 matched a separately retained synthetic backup. Repeat previews
showed no changes. This is a file-level recovery check, not a full machine
backup or proof of recovery of arbitrary application data.

A separate Ubuntu 24.04 cloud image passed the same reviewed Apache route.
The independent HTTP and file-hash checks passed after drift repair and
restoration. Standby/resume, detach and zero-change repeat passed. Both OS
variants also returned compiled state evidence through the isolated insight
route and generated an adoption draft. The owned guests were removed.

The isolated Kubernetes acceptance used two disposable Linux guests, a K3s
control plane and worker, provisioned through the reviewed guest route. Salt
configuration converged on repeat. A client on the control plane verified the
workload service before and after worker loss and rejoin. The test cordoned
the worker and explicitly removed its workload pod to demonstrate replacement
on the control plane. The separate power-cut test below measures one automatic
recovery interval. Control-plane HA, persistent-volume recovery and production
Kubernetes support remain unverified.
Both owned guests and their isolated network were removed after the test.

An additional isolated worker power-cut test used no cordon or pod deletion.
Two ready replicas were observed on the control plane after 361.37 seconds.
The surviving client recorded 164 correct responses and eight URL errors in
172 samples. The worker subsequently rejoined and Salt previews converged.
This result reflects the tested Kubernetes tolerations and is not a guarantee
of uninterrupted service or control-plane availability.

A separate staged recovery HTTP route used registered isolated adapters to
replace a PostgreSQL guest from a verified logical archive. The replacement
received a fresh pinned SSH identity, the reviewed role was applied, and a
synthetic query matched the original result after restore. Repeat Salt previews
had no changes. The archive covered the backup point only. This does not prove
continuous replication, production failover or a general-purpose restore
adapter. The portable recovery page remains planning-only without an explicitly
registered and verified executor.
