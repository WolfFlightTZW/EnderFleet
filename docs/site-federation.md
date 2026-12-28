## Site federation

Planned. Salt's [syndic topology](https://docs.saltproject.io/en/latest/topics/topology/syndic.html)
uses a syndic to relay jobs and events between a higher master and downstream
masters. A minion on the same machine as a local master does not by itself
provide this relay. Site-local Salt-SSH remains a separate transport.

Explore namespaced site inventory, client-controlled keys and configuration,
authenticated site links, least-privilege delegation and per-site audit.
Local recovery during upstream disconnection requires a separately approved
local policy. No automatic cross-site authority or failover is implied.
Validate versions, event routing, revocation and isolation in a disposable
two-site lab before claiming support.

The proposed overview keeps directly managed devices in their own section
and renders each child as a bounded card with its own device rows and health
counts. Child views have a breadcrumb and resolve All only within the child's
authorized scope. Parent-wide operations require separate explicit authority.
Keep stable site-qualified IDs independent of editable fleet display names.
Renaming a label must not change membership, keys, authorization or network
configuration. Disambiguate duplicate labels with stable IDs. Count a device
once only when its transport identities are verified to refer to the same
device. Show unverified mappings explicitly. These views and access controls
remain planned until tested with independently managed sites.

Keep **EnderFleet Command** as the product heading. Fleet Settings should
edit the parent display name, and subfleet creation and scoped settings
should edit child labels. Renaming must never alter stable IDs, membership,
credentials or authority. Duplicate labels should show the stable ID.
