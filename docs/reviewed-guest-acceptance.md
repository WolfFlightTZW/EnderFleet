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
