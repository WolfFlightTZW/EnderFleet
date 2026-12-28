# Sequential provider acceptance

Use one isolated lab at a time. Preserve existing guests, independent data and image caches. Record provider versions, exact owned IDs, timestamps, raw private evidence, and sanitized outcomes. Review scope before each mutation. Stop and preserve evidence on ambiguous identity or unexpected effects.

## Acceptance contract

For each supported route create two uniquely identified guests with separate database and file/web roles. Target 1–2 vCPU and 1–2 GiB each for Linux, with explicit disk budgets. Verify image provenance and checksum, scoped SSH host keys or independently verified native minion keys, application/client checks, repeat reconcile with the same identity and zero state changes, scoped synthetic drift and repair, graceful standby/resume, and exact owned cleanup. Keep reusable verified images and evidence. Never infer guest health from provider power state alone.

| Route | Evidence and next gate |
| --- | --- |
| Direct VMware Workstation | Two Debian guests passed Salt-SSH ping, PostgreSQL query, file checksum, zero-change repeat and same-UUID restart. Exact disposable guests removed. |
| Packer VMware ISO | Fresh Debian ISO build, SSH, export, two guest roles and repeat verification passed. See [evidence](provider-acceptance-evidence.md). |
| Vagrant VMware | Utility detection remains unverified for Workstation 26H2. Review official fixes before installing any code. No registry aliases or downgrade. |
| NoCloud and direct QEMU | Two Debian guests passed SSH, role application, client checks and zero-change repeat. Libvirt and portable EF execution remain separate gates. |
| Puppy Linux | Persistent frugal boot passed. Guest networking did not establish IPv4 or SSH; Salt remains unverified. |
| KIWI NG | Evaluate as an alternate image builder with reproducible recipes and signed inputs. |
| OpenTofu VMware | Review provider provenance, license, supported API and security before any acceptance run. |

Review [Packer VMware](https://developer.hashicorp.com/packer/integrations/vmware/vmware/latest/components/builder/iso), [NoCloud](https://docs.cloud-init.io/en/latest/reference/datasources/nocloud.html) and [KIWI NG](https://osinside.github.io/kiwi/index.html). Direct-provider acceptance does not establish portable EF UI execution or production readiness.
