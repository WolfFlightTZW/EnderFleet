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