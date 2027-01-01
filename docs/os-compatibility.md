# OS management compatibility

The [versioned matrix](../os-compatibility.json) records bounded observations
for a specific OS, release, architecture, provider and controller Salt
version. It is evidence, not certification. Unknown combinations remain
discoverable. Provider image verification, capacity, strict SSH identity and
live Salt checks still apply. A matching row never authorizes a deployment.

## Verified scope

| OS | SSH | Salt-SSH | Native minion / relenv |
|---|---|---|---|
| Fedora 45 x86-64 | Passed | Package/service apply and zero-change repeat | Untested |
| openSUSE Leap 16.1 x86-64 | Passed | Package/service apply and zero-change repeat | Untested |
| AlmaLinux 9.9 x86-64 | Passed | Passed with a scoped Python 3.11 interpreter | Untested |
| LordOS 0.8.10.5 x86-64 | Passed | Package apply and zero-change repeat on Debian 13 base | Untested |
| Alpine 3.25.1 x86-64 | Passed after account bootstrap correction | APK/OpenRC apply and zero-change repeat passed with scoped adapter | Untested |
| Tiny Hat 1.0.14 x86-64 | Pinned login and raw Salt command passed on an isolated boot | Readiness failed during SSH transport; state convergence unverified | Untested |
| SkillFishOS 26.06.5 generic x86-64 | Pinned login passed in live ISO | Thin transfer reported `file: not found`; installing the prerequisite failed with apt exit 100 | Untested |

The reviewed QEMU cloud-image tests used Salt 3008.7. On AlmaLinux the
system Python 3.9 could not evaluate a bundled Tornado union annotation.
The reviewed bootstrap installed Python 3.11 alongside it and selected that
interpreter through the guest's Salt-SSH roster. System Python was unchanged.
The raw SSH probe returned exit 7 and the expected stdout and stderr after a
simulated failed Thin capability check. This proves command transport, not
Salt state convergence in degraded mode.

Alpine's first bootstrap attempted an unavailable account creation path.
The corrected account and authorized-key ownership were checked, and pinned
SSH and Salt ping succeeded. The tested Salt bundle lacked the APK provider.
An explicitly enabled adapter used guarded native APK and OpenRC operations
to install chrony and enable and start chronyd. Apply and zero-change repeat
passed, with independent package and service checks. Native minion enrollment
and relenv remain untested.

LordOS used the upstream signed, checksum-pinned installer on a Debian 13
cloud guest. The reviewed package state and repeat passed. A separate
verification command had a shell escaping error, but an independent read-only
query confirmed the installed version. Desktop operation remains untested.

Tiny Hat used the signed upstream disk and a one-use boot copy with a
key-only SSH service and the upstream firewall command. Raw Salt-SSH
returned the expected output and exit code. Full Thin readiness did not pass;
the Salt SSH connection closed while a separately pinned SSH probe succeeded.
No state convergence or native minion result is claimed.

SkillFishOS used the checksum-verified generic live ISO, with a temporary
key-only SSH overlay. This was a live session, not an installed system.
The Salt 3008.7 SSH shim invoked `file`, which was absent. The attempted
guest package prerequisite transaction returned 100. Thin convergence,
raw Salt execution and native minion enrollment remain unverified. The
disposable guests and one-use staging were removed.

## Interpreting the data

The matrix uses `true` for an observed pass, `false` for an observed failure
and `null` for unverified. `thin_ping` records a ping independently of
`thin`, which requires a successful state apply and repeat. Native minion
enrollment and relenv are independent checks. Package and service names describe
the tested conventions, and may vary by release or image.

Provisioning can look up an exact row using `os_compatibility.lookup`.
The shared `preferred_paths` helper can prioritize a previously verified
interpreter among controller-approved paths. It never adds a path. A missing
or changed provider or Salt version leaves the original ordering unchanged.
The portable QEMU preview reports evidence only. Runtime probing and scoped
roster selection are part of the separately verified operational workflow.
The portable QEMU preview accepts an optional `os_profile` with `os`,
`release` and `arch` and reports matching evidence. The staged operational
provider also uses this lookup during preflight. Neither treats missing
evidence as an OS failure. Interpreter selection must check the actual
controller bundle and approved guest interpreter paths, then verify
`test.ping`, grains and state convergence. Install a supported side-by-side
runtime only through reviewed bootstrap. Do not replace system Python.

When Thin is unavailable, an explicitly scoped raw SSH command may remain
possible with the existing pinned host key. Report the actual transport,
exit code and output. Do not replay an ambiguously dispatched command or
translate Salt states into shell commands. See the operational implementation
boundary in [compatibility](compatibility.md).

Contribute sanitized release, architecture, provider, Salt version,
interpreter, bootstrap and repeat results. Record partial results and
limitations separately from successful management.
