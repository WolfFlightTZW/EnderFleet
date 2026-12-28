# Direct lab providers

The authenticated **Direct lab providers** link on the fleet overview opens
`/direct-labs`. It is disabled until the operator sets
`ENDERFLEET_DIRECT_LABS` to an absolute path to a private JSON configuration.
Keep that file outside Git. Only named entries are eligible. Use an isolated
lab root, verified images, and unique unused loopback ports.

Example configuration uses placeholders that must be replaced locally.

```json
{
  "demo-vmware": {
    "provider": "vmware",
    "root": "<absolute-empty-lab-root>",
    "template": "<absolute-powered-off-template.vmx>",
    "template_uuid": "<32-hex-bios-uuid>"
  },
  "demo-qemu": {
    "provider": "qemu",
    "root": "<absolute-empty-lab-root>",
    "base": "<absolute-verified-cloud-image.qcow2>",
    "sha512": "<128-hex-published-checksum>",
    "port": 2249
  }
}
```

VMware requires the vendor's `vmrun` on PATH and a powered-off template
outside the lab root. The adapter requests a full clone and verifies its
BIOS UUID differs from the source. VMX and disk files are retained.
The template must be suitable for cloning, with guest identity and SSH keys
rotated and enrolled independently before management. Provider power state
alone does not prove guest health.

QEMU requires Linux, KVM, a working libvirt session, `virsh`, `qemu-img`,
`genisoimage`, `ssh-keygen` and a locally installed Salt-SSH runtime.
The base image must match the published checksum. The adapter creates a
thin overlay, NoCloud seed, unique key pair and pinned host-key record in
the private project. User-mode networking forwards SSH to loopback only.
The seed contains private material and must remain protected.

Select a target and operation, preview its current provider identity, then
enter the exact target name and approve. Approval is short-lived, single-use,
session-bound and bound to the current configuration. A changed identity or
partial project requires inspection. Standby requests graceful shutdown;
start resumes the existing identity. Reconcile returns the observed running
identity without creating a duplicate. No destructive removal is exposed
on this route. An interrupted create may leave files for operator review.

The QEMU lab page also provides a fixed synthetic file-role preview/apply,
Salt ping and file proof. The direct-provider route covers lifecycle only.
The isolated VMware route passed start, reconcile, standby and resume with
the same UUID. Workstation assigned the clone UUID at first boot, so the
updated first-boot path is fixture-tested. Guest Salt enrollment and application
verification through that route remain unverified. The isolated libvirt route
passed deployment, Salt file-role convergence and client checksum checks.
Saved-state resume lost networking; a separately performed cold start restored
connectivity with the same UUID. Managed-save is not an OS shutdown. Detaching
a saved domain is blocked until its saved memory is separately reviewed.
See [acceptance evidence](provider-acceptance-evidence.md) and
[the sequential plan](sequential-provider-acceptance.md).
