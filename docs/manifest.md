# Snapshot manifest

Source revision 709bab41d540a2d1510bbd96cc8674979c0c28ec.

## Included and adapted

- Local first-run authentication and read-only Salt discovery/ping web entry point.
- Generic inventory merge, provider observation, topology validation, recovery
  planning and dependency-injected recovery workflow under provisioning/.
- A read-only synthetic provider fixture, synthetic Salt roster, pillar and
  optional web role under examples/, and offline tests.
- Recovery findings, architecture, security, contribution and license notes.

## Excluded or replaced

- Original Git history and all uncommitted working changes are excluded.
- Live pillars, rosters, credentials, session data, host keys and protected
  archives are replaced by synthetic examples and references.
- Machine-specific provider implementations, lab scripts, Windows and cloud
  adapters, arbitrary command consoles and live mutation routes are omitted.
- Raw logs, screenshots, benchmark files, local runtime configuration and
  private paths are excluded. The original repository remains the evidence
  source.
- The new UI is an intentionally limited read-only alpha. Planning code does
  not supply a live provider or restoration implementation.

The new repository starts with a fresh history. No remote or upload is part
of this snapshot. Review the included files and license decision before
sharing.