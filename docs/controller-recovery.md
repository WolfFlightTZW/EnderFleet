# Controller backup and migration planning

Status: proposed workflow. The portable candidate does not perform controller
migration or production failover.

Inventory the versioned application and Salt configuration, state and pillar
roots, roster references, authentication and audit stores, protected PKI and
secret-backend references. Back up protected material separately under
operator-controlled encryption and access policy. Never put private keys or
plaintext secrets in Git. Record the revision, backup time, checksums and
restore scope. Confirm the backup survives controller loss.

Restore to an isolated controller with a distinct identity and no production
listeners. Validate configuration, permissions, secret references, authentication
and read-only discovery against synthetic targets. Verify recovery of the
intended records and client access. Test trust rotation and revocation with
lab keys. Record elapsed recovery time and backup age.

A production transition requires an independently approved plan, verified
connectivity and a single authoritative controller. Preserve the old controller
and a rollback route until the new authority is confirmed. Cross-provider and
controller migration remain unverified.
