# Scoped local provider lifecycle

This v0.2 review feature operates only on existing, operator-enrolled resources.
It does not create resources, install packages, modify networking or delete data.
Configure ENDERFLEET_SCOPED_PROVIDERS to an operator-protected JSON file.

~~~json
{
  "demo-vm": {
    "kind": "libvirt",
    "name": "demo-vm",
    "identity": "11111111-1111-4111-8111-111111111111"
  }
}
~~~

For Docker use kind docker, the exact container name and full 64-character ID.
The container must carry the org.enderfleet.lab=true label. The libvirt adapter
uses only qemu:///session and verifies both name and UUID. Configure the
controller under the same authorized local account as the provider. Do not
expose the provider socket or grant additional privileges for this feature.

Open Scoped providers, preview start, standby or reconcile, then type the exact
target and approve. Approval expires and is single-use and session-bound.
The provider is inspected again before execution. Shutdown is graceful for
libvirt and verified within a bounded wait. Docker stop uses a 30-second
grace period and may forcibly terminate the container after that period.
Review this effect before approving. No automatic restart or cleanup occurs.

Tests use injected provider commands. Live QEMU and Docker acceptance for this
portable adapter remains pending. The separate operational lab results do not
establish portable adapter acceptance.

## Unattended guest boot readiness

For an Omarchy guest, select and document the boot-unlock policy before
deployment or recovery. Acceptance requires a cold boot, successful SSH and
Salt enrollment without interactive desktop login, and verification that
declared workloads resume. A running hypervisor or an open SSH port alone does
not establish application readiness.

For encrypted guests, consider a virtual TPM with a protected, persistent
state and an appropriate measured-boot policy, or a separately secured
network-bound unlock service. Verify hypervisor support and network availability
before choosing either. Retain a locally tested human recovery passphrase and
protect recovery material and backups outside the guest. Never reuse
credentials across guests or store unlock secrets in Git.

Omarchy's passwordless-login utility can embed an unencrypted LUKS unlock key
in boot images. Its one- or three-boot grants limit normal exposure time, and
its permanent setting remains active until disabled. Copies of boot images
remain sensitive until the corresponding LUKS slot is revoked. Use this only
as an explicitly approved isolated-lab exception with the physical theft risk
understood. Review wake and desktop login behavior separately.

These are acceptance criteria and options. Unattended Omarchy guest boot and
recovery have not been verified by this portable adapter. Record the selected
policy, cold-boot result, service checks, fallback and rollback before declaring
the guest ready. See [systemd enrollment](https://www.freedesktop.org/software/systemd/man/latest/systemd-cryptenroll.html)
and [network-bound disk encryption](https://docs.redhat.com/en/documentation/openshift_container_platform/4.17/html/security_and_compliance/network-bound-disk-encryption-nbde).
