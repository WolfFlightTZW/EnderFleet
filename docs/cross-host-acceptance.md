# Cross-host discovery acceptance

A separate Debian 13 KVM guest on a different host enrolled with the isolated
Ubuntu 24.04 WSL Salt 3008.7 master. The guest and WSL target both returned
true for test.ping and reported distinct OS/kernel grains. The authenticated
EF discovery and audit API found both accepted minions without a host list.

The Debian guest reported nginx running, PostgreSQL absent, and an HTTP
client check passed. The WSL target reported its custom PostgreSQL unit
running, nginx inactive, and a synthetic SQL query returned one row.
The audit suggested web with medium confidence on Debian. On WSL it suggested
both web and database with low confidence from installed packages. A custom
service unit was not recognized as PostgreSQL by the name heuristic. Package
presence does not establish running workload ownership. Negative service
checks were performed separately through Salt.

No cross-host Salt-SSH proof was completed. The extra SSH forward conflicted
with the guest loopback port, and was not used. The guest was shut down via
Salt and its QEMU process was verified absent. The dedicated lab tunnel and
master were stopped and the lab distro terminated. After evidence review, the
isolated lab disks, seed, temporary tunnel keys and distro were removed.
The permanent Salt-managed package state remains.
The initial NoCloud seed lacked Rock Ridge filenames; the next attempt hit
a Salt package conffile prompt. A fresh overlay with a Salt drop-in and
noninteractive install succeeded. No production configuration was changed.