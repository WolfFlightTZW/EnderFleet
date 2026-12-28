# Independent discovery acceptance

A fresh candidate checkout ran on Ubuntu 24.04 WSL2 with Salt 3008.7.
The clean checkout was 9bb9058. The review branch adds a bounded
read-only discovery prototype. No production controller or inventory was used.

## Results

- The isolated Salt master discovered two targets from its roster and accepted
  minion key directory without an EnderFleet host list.
- Both Salt-SSH and native minion returned true for test.ping and returned
  Ubuntu 24.04 grains through the authenticated HTTP API.
- The reviewed native role preview returned one successful file state with
  an empty changes mapping. The fixture was already converged.
- The prototype returned 550 installed packages on each endpoint and
  identified nginx and PostgreSQL as low-confidence suggestions.
- Both endpoints share one OS and network namespace. Their inventories overlap.
  Neither the package list nor the observed ports establish workload ownership.
  The PostgreSQL fixture returned one synthetic row and the web fixture
  returned its synthetic page. These were independent client checks.
- The original candidate passed 21 tests. The review branch passed 26 tests.
  The final authenticated HTTP run completed at 15:29:20 Pacific.
- Package installation in the isolated distro ran from 15:10:35 to 15:11:23
  Pacific. Full setup included image import, clone, configuration and checks
  and took longer. The lab services were stopped and the distro terminated
  after testing. The isolated lab distributions and their files were later
removed after sanitized evidence was committed.

## Setup finding

The initial Salt-SSH grain query failed strict host-key verification even
though the roster and master configuration were readable. Explicitly passing
the operator's independently pinned known-hosts file to Salt-SSH succeeded.
The review branch supports an explicit known-hosts path and keeps strict
verification enabled. The initial HTTP harness also expected an obsolete
page token format. The corrected harness used the actual rendered entry page.

## Limits and next steps

This proves two transports against one isolated OS, not separate physical
hosts. The API and rendered page were checked through authenticated HTTP.
A separate browser click-through was not verified. Role suggestions are
review checklists, not executable state or a claim of authoritative ownership.
No automatic adoption, provider deployment, production access, cross-host
recovery, or public push was performed. Test isolated endpoints on separate
OS instances and validate full desired-state coverage before adoption.