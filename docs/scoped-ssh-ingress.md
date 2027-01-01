# Scoped SSH ingress

A bounded disposable-guest test exercised the reviewed Salt firewall adapter.
It measured the source and interface of a pinned SSH connection, verified a
private peer could connect before the change, and confirmed that new SSH
connections from that peer were denied afterward. A fresh controller connection,
rsync transfer, and an already authenticated session remained functional.
The repeat state run reported no changes, and the guests and test network were
removed.

This result applies to the tested existing-target adapter and network path.
An IP source can identify a shared NAT endpoint, so it cannot by itself
distinguish the controller from other clients behind that endpoint. SSH key
authentication remains necessary. New-guest enforcement is not yet verified.

Updates-only outbound access remains unverified. A destination-port allow rule
cannot distinguish package downloads from other HTTPS traffic. A supported
design needs a reviewed repository-aware proxy or gateway, controlled DNS,
denial of direct egress, and positive package-update and negative non-repository
tests. No physical-host firewall changes are implied by this example.
