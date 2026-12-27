# Alpha scope

The local web entry point supports first-run authentication, discovery from a
local Salt configuration and an explicitly selected read-only ping. Accepted
key presence alone does not establish connectivity. External roster plugins,
complex master includes, cloud APIs and remote access are not verified.

The provisioning, topology and recovery modules provide planning primitives.
Provider execution, arbitrary command consoles, package adoption, automated
recovery, Windows and cloud orchestration are not enabled in this snapshot.
The source development environment has additional lab integrations that have
been intentionally excluded. No live recovery has been tested from this
snapshot. No production failover has been demonstrated.

The example state is a non-mutating review marker. Operators must review
real states and pillar separately. A healthy ping does not establish service
health or recovery readiness.

## Release gates

Review dependencies and licenses, select a project license, test an isolated
Salt installation and complete an independent security review before broader
distribution. Do not expose the development server to a network.

The portable console provides bounded read-only Salt queries. Reviewed native-minion roles support explicit preview/apply. Provider planning uses a synthetic inspection fixture; live provider execution and Windows command transport remain outside portable acceptance.
