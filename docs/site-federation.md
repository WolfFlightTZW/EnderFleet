## Site federation

Salt's [syndic topology](https://docs.saltproject.io/en/latest/topics/topology/syndic.html)
uses a syndic to relay jobs and events between a higher master and downstream
masters. A minion on the same machine as a local master does not by itself
provide this relay. Site-local Salt-SSH remains a separate transport.

Explore namespaced site inventory, client-controlled keys and configuration,
authenticated site links, least-privilege delegation and per-site audit.
Local recovery during upstream disconnection requires a separately approved
local policy. No automatic cross-site authority or failover is implied.
An isolated two-site physical lab verified distinct child masters and two
managed guests per site. Parent and child scoped ping, service checks,
independent web/database client checks and repeat zero-change state previews
passed. A child-authorized synthetic web repair restored the client response.
For one sampled outage at each site, both child and parent event feeds
contained the correctly attributed service beacon. This does not establish
delivery of every event or upstream replication of full repair receipts.
Site-local authority and independent verification remain essential.

The operational lab dashboard uses explicit site mappings and scoped views.
Portable deployment, access-control administration across sites, event
aggregation and unattended recovery require further independent acceptance.
No automatic cross-site action is enabled by this documentation.

The operational lab overview keeps directly managed devices in their own section
and renders each child as a bounded card with its own device rows and health
counts. Child views have a breadcrumb and resolve All only within the child's
authorized scope. Parent-wide operations require separate explicit authority.
Keep stable site-qualified IDs independent of editable fleet display names.
Renaming a label must not change membership, keys, authorization or network
configuration. Disambiguate duplicate labels with stable IDs. Count a device
once only when its transport identities are verified to refer to the same
device. Show unverified mappings explicitly. These views and access controls
remain unverified in the portable candidate. The isolated operational lab
verified two child scopes, their distinct inventory and rejection of
cross-scope queries. Display labels do not authorize access.

Keep **EnderFleet Command** as the product heading. Fleet Settings should
edit the parent display name, and subfleet creation and scoped settings
can edit child labels in the operational lab. Renaming must never alter stable IDs, membership,
credentials or authority. Duplicate labels should show the stable ID.
