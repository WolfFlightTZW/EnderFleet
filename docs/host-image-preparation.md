# Reviewing a new fleet host

An enrolled host can have sufficient compute capacity while lacking a
verified boot image. Treat host eligibility, image preparation, fleet
registration and guest deployment as separate review steps.

The staged operational Designer adapter resolves the host and image from
controller-owned bindings. It checks the source digest and destination
before offering image preparation. Approval is scoped to that binding and
digest. The transfer uses a temporary file, verifies its checksum and
publishes without overwriting an existing destination. It reserves room
for the proposed logical disk and a storage margin. Capacity is checked
again before registration and guest provisioning.

The portable test suite for the staged adapter uses temporary files and
blocks network connections. It covers changed images, insufficient space,
approval scope, repeat preparation and registration. Read-only operational
checks can establish host capacity and image identity, but cannot establish
that a guest boots or that a live transfer succeeded. The staged adapter
requires review and a controlled rollout before it is available in a live
portal. No registration or deployment is implied by a successful preflight.
