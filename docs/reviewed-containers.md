# Reviewed private containers

An optional controller registration enables the container review/apply routes.
The registration must be an owner-only JSON file containing `salt_config` and
`sites`. Each site maps to a `target`, `transport` and `images` mapping of
approved aliases to locally available digest-pinned images. Set
`ENDERFLEET_CONTAINER_REGISTRATION` and `ENDERFLEET_CONTAINER_WORKSPACE` to
absolute paths. The workspace must already exist and be owner-only. Configure
strict SSH host verification for Salt-SSH. Registration is disabled by default.

The bounded adapter uses the existing Docker lab lifecycle driver through the
enrolled Salt transport. Its current workload is a synthetic HTTP response on
port 8080 using BusyBox utilities in an approved image. Networking is `none`,
with no published ports, host mounts or privileged mode. It is suitable for
isolated acceptance, not a general production container platform. The image
must already be present. Review and apply require separate authenticated
requests, a single-use approval and an exact plan hash. Lifecycle removal
requires the owned container to be stopped first.

The review routes are `/api/designer-container-review` and
`/api/designer-container-apply`. The former accepts an exact `spec` with `site`,
`name`, `image` and `body`, and optionally a lifecycle `operation`. The latter
accepts `approval`, `sha256`, `confirm` and `lifecycle`. The UI integration for
general conversational container plans and shared fleet enrollment remains
unverified in this portable application. Do not infer general Docker or
Kubernetes deployment support from the bounded test.

The isolated live acceptance used an existing pinned local image, Salt-SSH,
an independent HTTP request inside the container, repeat reconciliation,
standby/start and exact removal. No external network access or public ingress
was enabled. Existing containers were left alone.
