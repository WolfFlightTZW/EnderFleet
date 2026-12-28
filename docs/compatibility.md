# Compatibility matrix

| Capability | Portable alpha |
|---|---|
| Salt-SSH and native minion discovery | Implemented, configuration-dependent |
| Salt ping, grains, package version, uptime | Read-only query console |
| Native minion registered SLS | Preview and explicit apply |
| Windows SSH commands | Not included in portable alpha |
| Provider lifecycle | Offline planning and classification only |
| Recovery | Planning and synthetic fixtures, live recovery not included |

## Verified clean-room controller

Windows 11 laptop, Ubuntu 24.04 WSL2, Salt 3008.7, fresh GitHub candidate
checkout. Independent controller and separately configured native-minion and
Salt-SSH endpoints within one isolated distro passed actual EF ping and grains.
Authenticated registered synthetic state preview/apply passed, with zero changes
on repeat preview. All 20 tests passed without a production controller.
Separate physical hosts, provider execution and full command parity were not
verified by this test.

See reviewed-roles.md for operator registration. Test each controller OS and
Salt version before relying on it. The operational lab's successful file repair
is separate evidence and does not establish portable live acceptance.

## Planned acceptance

VMware Workstation with Vagrant vmware_desktop requires separately verified
vendor installers, VMware Utility and the Vagrant plugin. No live VMware
acceptance has passed. Kaggle private job lifecycle and ARM64 Pi role testing
remain separate proposed portable acceptance tests. See v0.2-acceptance.md.
The v0.2 review branch adds scoped libvirt and Docker lifecycle controls
with mocked acceptance only. See [scoped providers](scoped-providers.md).
The VirtualBox test established creation, reconcile and graceful shutdown;
stable resume and Salt application/client acceptance remain open.