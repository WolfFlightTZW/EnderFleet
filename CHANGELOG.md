# Changelog

## Unreleased

- Extend the scoped SSH ingress acceptance notes with the staged new-guest
  review path and its controller, peer, and repeat-convergence checks.
  Updates-only egress remains unverified.

- Document bounded [scoped SSH ingress verification](docs/scoped-ssh-ingress.md),
  shared-NAT identity limits and the separate updates-only egress gap.

- Document bounded SSH file-transfer verification and the separate ingress
  and egress enforcement gaps. See [file-transfer coverage](docs/file-transfer-coverage.md).

- Document staged host-image preparation, separate approval boundaries and
  the limits of read-only preflight and offline transfer tests. See
  [host image preparation](docs/host-image-preparation.md).

- Document bounded operational remote-advisor browser and reviewed guest
  acceptance, including shared inventory cleanup and provider limitations.
  See [remote advisor acceptance](docs/remote-advisor-acceptance.md).

- Record bounded Tiny Hat raw SSH and SkillFish live-ISO SSH results,
  including unresolved Thin prerequisites and transport limits, in the
  [OS compatibility guide](docs/os-compatibility.md).

- Document two bounded unattended Server 2025 A–C passes, native Salt
  convergence and service repair, with the tested nested-virtualization
  limitation. See [Windows acceptance](docs/windows-server-unattended.md).

- Add a bounded interpreter preference helper to the OS evidence lookup.
  Only already-approved paths may be reordered. Portable preview remains
  read-only and does not establish Salt convergence.

- Record Alpine's bounded APK/OpenRC Salt-SSH apply and zero-change repeat,
  including the scoped adapter and untested native-minion boundary.

- Document staged Designer workload verification, explicit response-text
  correction and the limits of isolated container-network evidence.

- Record bounded LordOS package convergence on a Debian 13 cloud base, with
  independent version verification and desktop/native-minion limits.

- Add a versioned OS evidence matrix and optional QEMU preview lookup.
  Record AlmaLinux's scoped Python 3.11 Salt-SSH convergence and raw-command
  proof, and distinguish Alpine's successful ping from unverified state
  convergence. See [OS management compatibility](docs/os-compatibility.md).

- Record bounded Fedora and openSUSE cloud-image QEMU/Salt acceptance and
  the unresolved Alpine SSH bootstrap in the [compatibility matrix](docs/compatibility.md).

- Add practical centralized troubleshooting and scoped maintenance examples,
  including crawler verification and portable console limitations.

- Record bounded reviewed Vagrant NAT and internal-network acceptance,
  native Salt prerequisite failures and cleanup limits in
  [Vagrant evidence](docs/msi-vagrant-evidence.md). K3s recovery remains
  unverified.

- Record the fresh authenticated database build and the bounded cloud
  follow-up failure in [Designer acceptance](docs/file-sharing-acceptance.md).

- Record fresh authenticated local-advisor file-sharing acceptance and the
  bounded cloud-advice validation result in the file-sharing evidence.

- Record bounded SMB read/write, inventory and cleanup evidence, including the
  captured-advice replay and unresolved cloud HTTP 400, in
  [file-sharing acceptance](docs/file-sharing-acceptance.md).

- Add format-aware Salt ownership annotations and manifest metadata for generated
  files, including section and immutable-artifact handling. Apply the helper
  to generated beacon configuration. See [Salt ownership](docs/salt-ownership.md).

- Add a shared reviewed controller schedule registry, scoped Salt worker and
  schedule overview with bounded windows and durable run claims. Resident
  execution and reboot scheduling remain disabled. See
  [maintenance schedules](docs/orchestrator-schedules.md).
- Add read-only durable guest disk identity checks with regression coverage for
  device renumbering and replacement. Live provider recovery integration remains
  pending.

- Add opt-in, digest-pinned private Docker acceptance routes using the existing
  scoped lifecycle driver. Document the verified narrow workload and limits in
  [Reviewed private containers](docs/reviewed-containers.md).

- Record the bounded Vagrant and incremental existing-device Designer
  acceptance, including provider ingress evidence and conversational limits,
  in [Designer acceptance](docs/designer-incremental-acceptance.md).

- Record a separately verified Ubuntu 24.04 reviewed guest variant alongside
  the corrected Debian 13 result.

- Correct the reviewed Apache guest's OS attribution to Debian 13, based on
  the verified image checksum.

- Record a bounded bidirectional replacement test through the isolated reviewed
  orchestration routes, separately from the underlying provider baseline.

- Allow recovery planning to recognize explicit provider readiness, with a
  regression test. Record the bounded logical database recovery in
  [reviewed guest acceptance](docs/reviewed-guest-acceptance.md).

- Record autonomous K3s worker-loss recovery timing and client errors in
  [reviewed guest acceptance](docs/reviewed-guest-acceptance.md).

- Record a further bidirectional routing repeat, including two connection
  failures and the limits of the [cluster evidence](docs/cluster-acceptance.md).

- Document isolated alternate-workload, file recovery and bounded K3s
  workload recovery acceptance in the
  [reviewed guest notes](docs/reviewed-guest-acceptance.md). Automatic Kubernetes
  failure detection and persistent-volume recovery remain unverified.

- Document the isolated reviewed QEMU new-guest deployment, independent
  workload check, convergence and VirtualBox boot limitation in
  [reviewed guest acceptance](docs/reviewed-guest-acceptance.md).

- Record the content-aware readiness follow-up and residual connection
  failures in the [cluster acceptance notes](docs/cluster-acceptance.md).

- Record the sustained bidirectional routing regression, observed errors and
  recovery limits in the [cluster acceptance notes](docs/cluster-acceptance.md).

- Document bounded weighted-routing rebuild evidence and remaining
  [cluster acceptance gaps](docs/cluster-acceptance.md).

- Clarify portable monitoring acceptance and execution limits in
  [monitoring coverage](docs/monitoring-increment.md).

- Document encrypted Omarchy guest unattended-boot and recovery acceptance,
  including protected recovery and explicit lab-only keyfile risks.

- Record isolated two-site Salt syndic acceptance, scoped inventory and
  sampled child/parent beacon evidence. Full event and repair-receipt
  aggregation remains unverified.
- Document operational fleet display names separately from stable scope IDs
  and the pending operator-selected third-guest Designer acceptance.

- Add opt-in durable read-only polling, scoped remediation contracts, a
  scheduled-policy review queue and bounded service diagnostics.
- Document isolated native beacon/repair tests, provider and recovery
  limitations, and planned site federation. Live automatic remediation and
  physical subfleet integration remain unverified.
- See [development update](docs/development-update.md).

- Add opt-in browser-independent read-only polling, protected diagnostic
  summaries, and a persistent scheduled-policy review queue.
- Add scoped remediation contracts and isolated native beacon acceptance
  evidence. The example reactor previews only; live automatic execution is
  disabled in the portable web application.
- Document provider recovery boundaries and future site-scoped fleet names
  and hierarchy. Physical cross-site deployment remains unverified.

- Scheduled remediation is a design proposal. No live scheduler or reactor
  is enabled. See [policy](docs/orchestration-policy.md).

## v0.2.0-alpha · community development

- Add opt-in provider review routes, state discovery, adoption drafts,
  bounded monitoring, storage classification and recovery evidence.
- Add conversational design drafts and scoped policy evaluation.
- Verify isolated EF libvirt deployment, Salt file convergence, client
  checksum and drift repair. Saved-state networking failed; cold start passed.
- Verify Workstation lifecycle after separate first-boot identity handling.
  The corrected first-boot route is fixture-tested. VMware guest role
  verification through EF remains unverified.
- Record experimental Puppy Salt-SSH and native-minion results. See
  [compatibility](docs/compatibility.md) for scope and limitations.

- Add authenticated opt-in direct VMware and QEMU lifecycle review routes. VMware clone and identity behavior is fixture-tested; live portable execution remains unverified.
- Verify a corrected Puppy Packer build, strict SSH after cold boot, and Salt-SSH synthetic file convergence. Document firewall, TCP-wrapper and savefile ownership fixes and remaining compatibility limits.
- Record experimental native Salt 3008.6 ping, file convergence and cold-boot reconnection on Puppy. Document the local libvirt/KVM prerequisite blocker.

- Specify the proposed conversational Infrastructure Designer and isolated DNS acceptance scenario.
- Record direct VMware, Packer ISO and NoCloud/QEMU application acceptance, including limitations of the Puppy persistent-boot test. These direct-tool results do not certify portable EF execution.
- Add a sequential provider acceptance contract and evidence for identity, role convergence and cleanup.

- Add authenticated metadata-only controller and replica recovery planning with validation tests.

- Add opt-in existing-resource libvirt and Docker lifecycle controls, with fixture tests.
- Add read-only replica planning and document controller recovery and Phase 3 authority design.

- Add opt-in local Windows provider bridge and guarded partial-project review.
- Record VirtualBox lifecycle limitations and VMware, Kaggle and ARM64 acceptance plans.

- Distinguish installed package suggestions from observed running-service evidence.
- Add VMware, Kaggle and ARM64 acceptance plans without claiming live support.

- Add validated read-only DR verification records with scope, revision, age and client proof.
- Local review work on scoped provider lifecycle and recovery evidence.
- Add bounded guest blueprints and authenticated local Vagrant preview, deploy, reconcile, standby and start routes. Live Vagrant acceptance is pending.

## [v0.1.0-alpha](https://github.com/WolfFlightTZW/EnderFleet/releases/tag/v0.1.0-alpha) · 2026-12-27

### Added
- Portable read-only Salt console and synthetic provider inspection.
- Apache 2.0 licensing and getting-started/compatibility guides.
- Registered native-minion role previews and explicit single-use apply approvals.
- Read-only controller readiness and grain selection for discovered Salt targets.
- Grain filtering offers observed values and matching counts, with a fleet return link.
- Coverage feedback templates, post-alpha roadmap and private sync guide.

### Changed
- The local entry point uses loopback port 8765.
- Setup guidance distinguishes Salt-SSH from a native master.

### Fixed

- Bind the role page CSRF token to the running entry point.
- Add anti-framing, no-store and content-type protection headers.
- Restrict grain queries to the documented safe fields and reject option-like
  query arguments. Add a configurable loopback test port.
- Target validation rejects unknown grain-query targets.

### Verified
- Local authentication, discovery and bounded grain parsing tests.

### Clean-room findings

- Acceptance ran on a fresh Windows 11 laptop with Ubuntu 24.04 WSL2,
  an independent Salt 3008.7 controller and the GitHub candidate checkout.
  No production controller was needed. Provider execution and full command
  parity were outside this single-distro test.

- Fresh Ubuntu WSL lacked python3-venv and Salt packages in the default APT
  sources. Documented the venv prerequisite and official Salt DEB repository.
- Isolated acceptance required free loopback ports, an SFTP subsystem and a
  pinned SSH host key. WSL transient units did not persist between invocations.
- Ubuntu 24.04 / Salt 3008.7 passed 20 tests, authenticated discovery, both
  transport pings and grains, registered file-role preview/apply and a
  zero-change repeat preview. Both transports addressed one disposable
  distro, not separate physical machines.

### Known limitations
- Live provider execution and full console parity are outside this portable alpha.
- Cross-provider and controller migration and independent-volume attachment
  remain unverified. Other controller operating systems need acceptance tests.
- No public network deployment is supported.
## Unreleased

- Document bounded MSI Vagrant Salt prerequisite convergence and partial
  three-node results, including the unresolved transport failure.

