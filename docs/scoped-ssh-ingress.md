# Scoped SSH ingress

A bounded disposable-guest test exercised the reviewed Salt firewall adapter.
It measured the source and interface of a pinned SSH connection, verified a
private peer could connect before the change, and confirmed that new SSH
connections from that peer were denied afterward. A fresh controller connection,
rsync transfer, and an already authenticated session remained functional.
The repeat state run reported no changes, and the guests and test network were
removed.

The staged new-guest route was also tested through authenticated review and
apply. It bound a registered peer and the guard implementation into the
review, then measured the pinned management path after enrollment. The peer
connected before the change and was denied afterward. Controller rsync,
fresh management access and an established session succeeded, with zero
changes on repeat. Both guests and the private switch were removed.

This result applies to the tested adapters and network paths. New-guest
enforcement requires an explicitly verified image and a reachable registered
peer. It is not installed in the live portal.
An IP source can identify a shared NAT endpoint, so it cannot by itself
distinguish the controller from other clients behind that endpoint. SSH key
authentication remains necessary.

Updates-only outbound access remains unverified. A destination-port allow rule
cannot distinguish package downloads from other HTTPS traffic. A supported
design needs a reviewed repository-aware proxy or curated mirror, controlled
DNS, denial of direct IPv4 and IPv6 egress, and positive package-update and
negative non-repository tests. No approved egress adapter was found in the
tested policy. A check of selected local proxy services found none running.
This does not rule out an external proxy. No physical-host firewall changes
are implied by this example.
