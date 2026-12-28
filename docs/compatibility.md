# Compatibility matrix

## Portable alpha

| Capability | Status |
|---|---|
| Salt-SSH and native minion discovery | Implemented, configuration-dependent |
| Salt ping, grains, package version, uptime | Read-only query console |
| Native minion registered SLS | Preview and explicit apply |
| Windows SSH commands | Not included in portable alpha |
| Provider lifecycle | Synthetic planning only |
| Recovery | Planning and synthetic fixtures |

## Verified clean-room controller

Windows 11 laptop, Ubuntu 24.04 WSL2, Salt 3008.7, fresh GitHub candidate
checkout. An independent controller and separately configured native-minion and
Salt-SSH endpoints within one isolated distro passed actual EF ping and grains.
Authenticated registered synthetic state preview/apply passed, with zero changes
on repeat preview. All 20 tests passed without a production controller.
Separate physical hosts, provider execution and full command parity were not
verified by this test.

See [reviewed roles](reviewed-roles.md) for operator registration. Test each
controller OS and Salt version before relying on it. The operational lab's
successful file repair is separate evidence.

## v0.2 review and direct-provider evidence

See [sequential acceptance](sequential-provider-acceptance.md) and
[actual results and limitations](provider-acceptance-evidence.md). Direct VMware
Workstation, Packer VMware ISO and NoCloud/QEMU tests passed application and
repeat checks using vendor tools and Salt-SSH. These tests do not establish
portable EF UI execution. The VirtualBox resume and application acceptance
remain incomplete. Puppy persistent boot passed, but SSH connectivity and
Salt management remain unverified. Vagrant VMware utility compatibility remains
unverified. Other controller OSes need acceptance tests.

The v0.2 review branch adds scoped libvirt and Docker lifecycle controls with
fixture tests. See [scoped providers](scoped-providers.md) and
[the acceptance matrix](v0.2-acceptance.md).