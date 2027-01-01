# Compatibility matrix

See [Windows Server unattended acceptance](windows-server-unattended.md) for
two operational A–C passes and the unverified nested Hyper-V boundary.
Portable Windows deployment remains unverified.

See the [OS management matrix](os-compatibility.md) for per-release SSH,
Salt-SSH, interpreter and native minion evidence. The portable QEMU preview
can report exact matching records. Full runtime selection and raw-command
fallback are staged operational changes and are not enabled by the portable
read-only console.

## v0.1 portable alpha baseline

| Capability | Status |
|---|---|
| Salt-SSH and native minion discovery | Implemented, configuration-dependent |
| Salt ping, grains, package version, uptime | Read-only query console |
| Native minion registered SLS | Preview and explicit apply |
| Windows SSH commands | Not included in portable alpha |
| Provider lifecycle | Opt-in local lab controls; uneven live coverage |
| Recovery | Planning and synthetic fixtures |

## Verified clean-room controller

Windows 11 laptop, Ubuntu 24.04 WSL2, Salt 3008.7, fresh GitHub candidate
checkout. An independent controller and separately configured native-minion and
Salt-SSH endpoints within one isolated distro passed actual EF ping and grains.
Authenticated registered synthetic state preview/apply passed, with zero changes
on repeat preview. All 20 tests passed without a production controller.
Separate physical hosts, provider execution and full command parity were not
verified by this test.

See [reviewed roles](reviewed-roles.md) for operator registration. Test each
controller OS and Salt version before relying on it. The operational lab's
successful file repair is separate evidence.

## v0.2 review and direct-provider evidence

See [sequential acceptance](sequential-provider-acceptance.md) and
[actual results and limitations](provider-acceptance-evidence.md).
The portable provider routes have different levels of verification.
See [scoped providers](scoped-providers.md) and
[the acceptance matrix](v0.2-acceptance.md).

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

## Additional cloud-image acceptance

| Image | Verified scope |
|---|---|
| Fedora 45 x86-64 | Signed cloud image, reviewed QEMU guest, chrony/chronyd, strict SSH, zero-change Salt repeat and owned cleanup |
| openSUSE Leap 16.1 x86-64 | Signed cloud image, reviewed QEMU guest, chrony/chronyd, strict SSH, zero-change Salt repeat and owned cleanup |
| Alpine 3.25.1 x86-64 | Signed image and console boot verified. Pinned SSH account did not become usable in the bounded attempts, so Salt convergence remains unverified |

These tests used isolated provider policies. They do not establish native
minion enrollment, general installer support, or VirtualBox compatibility.

Omarchy encrypted-guest unattended boot remains unverified. See the
[deployment readiness criteria](scoped-providers.md#unattended-guest-boot-readiness).
