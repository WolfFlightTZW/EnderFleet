# Post-alpha roadmap

These are proposals for community feedback. See [scope](scope.md) for current
capabilities.

Build New would draft a versioned blueprint from requirements, capacity and
available providers. Discover Existing would audit an unfamiliar enrolled host
using read-only OS, role, package, service and port observations. Adoption
requires review. An unknown disposable VM is a future acceptance test.

An Infrastructure Designer could show declared and observed topology,
dependency edges, communication flows, placement and control authority.
An optional advisory LLM could suggest structured alternatives from sanitized
input. Validate capacity and provider compatibility, review and version the
blueprint, then explicitly approve deterministic provider and Salt actions.

Explore Salt beacons and reactors for events, operator-configured remediation,
and an Orchestrate workflow editor with dependency, preview and verification
steps. See [Salt orchestration](https://docs.saltproject.io/en/latest/topics/orchestrate/orchestrate_runner.html).

Workload migration would rebuild on a compatible provider, restore separately
managed data and verify clients before an approved transition. Controller
migration would require protected configuration, repository, inventory, PKI,
secret references, authentication, audit and data backups. Verify connectivity
and one authoritative controller before retiring the old one. Cross-provider
and controller migration remain unverified.

Invite reproducible controller OS, transport, provider and recovery tests.
Python is the current backend. Alternative clients and future language
implementations are optional community directions.

[Unattended workflow proposal](unattended-workflows.md) describes scoped prior approval and audit requirements.

See [v0.2 acceptance and backlog](v0.2-acceptance.md) for evidence boundaries.

## Phase 3 policy design

See [orchestration authorization](orchestration-policy.md) for scoped
operator authority, restrictive overrides, separately approved DR and
acceptance criteria. [Controller recovery](controller-recovery.md) describes
the proposed isolated backup and migration exercise. Neither enables
automatic live actions.