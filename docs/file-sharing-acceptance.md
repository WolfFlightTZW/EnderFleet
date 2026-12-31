# Bounded file-sharing acceptance

An isolated reviewed guest used a locally registered Samba configuration with
loopback-only access. A real SMB client wrote and read a synthetic file and
compared its bytes. A repeat Salt run reported no changes. The guest appeared
in scoped inventory and was removed through the reviewed lifecycle, restoring
the baseline.

The successful provider run replayed a captured local-advisor proposal. A fresh
local conversation selected the workload, while the controller supplied the
reviewed state mapping. Two cloud-advisor requests returned HTTP 400 before
producing advice. Cloud-to-build acceptance remains unverified. No external
network denial probe was performed for this loopback-only test.

The initial provider preview timed out. The subsequent replay waited for
cloud initialization and used a bounded longer Salt transport timeout. These
results cover the tested image and scope only.
