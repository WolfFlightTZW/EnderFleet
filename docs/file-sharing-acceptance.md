# Bounded file-sharing acceptance

An isolated reviewed guest used a locally registered Samba configuration with
loopback-only access. A real SMB client wrote and read a synthetic file and
compared its bytes. A repeat Salt run reported no changes. The guest appeared
in scoped inventory and was removed through the reviewed lifecycle, restoring
the baseline.

An additional isolated, authenticated headless UI run used fresh local-model
responses and the normal review and apply routes. The controller supplied its
registered state mapping. The build, convergence, scoped inventory and SMB
roundtrip were verified, and the owned guest was removed. An earlier browser
deadline expired while the build continued, so the build was checked before
cleanup. The browser build deadline has been extended.

A separate fresh local-advisor UI run also applied and verified a basic web
service, confirmed scoped enrollment and zero-change convergence, and removed
the owned guest. Both runs used isolated acceptance registrations.

Earlier cloud requests returned HTTP 400 without retained error details.
With the staged transport, a subsequent paced request returned HTTP 200 and
completed advice, but its execution proposal failed validation. A second paced
request returned HTTP 503 followed by HTTP 200 after backoff, with the proposal
still rejected. The staged change preserves advice and blocks invalid plans.
No cloud build was verified. No external network denial probe was performed for the
loopback-only test.

A separate fresh authenticated local-advisor database run applied a reviewed
PostgreSQL guest, passed an independent SQL query, showed scoped enrollment
and zero-change convergence, and removed the guest. The SQL probe did not
establish reboot persistence. A paced cloud database conversation returned
advice but failed dependency validation. A corrected follow-up encountered
503, 503 and 429, so cloud-to-build remains unverified.

The initial provider preview timed out. The subsequent replay waited for
cloud initialization and used a bounded longer Salt transport timeout. These
results cover the tested image and scope only.
