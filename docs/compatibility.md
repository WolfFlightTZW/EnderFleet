# Compatibility matrix

| Capability | Portable alpha |
|---|---|
| Salt-SSH and native minion discovery | Implemented, configuration-dependent |
| Salt ping, grains, package version, uptime | Read-only query console |
| Native minion registered SLS | Preview and explicit apply |
| Windows SSH commands | Not included in portable alpha |
| Provider lifecycle | Offline planning and classification only |
| Recovery | Planning and synthetic fixtures, live recovery not included |

See reviewed-roles.md for operator registration. Test each controller OS and
Salt version before relying on it. The operational lab's successful file repair
is separate evidence and does not establish portable live acceptance.
