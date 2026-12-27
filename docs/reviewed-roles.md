# Reviewed minion roles

In the selected Salt configuration directory, an operator may create
`fleet-role-registry.yml` containing exact accepted minion IDs and allowed SLS
names, for example:

```yaml
node-a:
  - roles.web
```

Keep this file operator-owned. Connect an existing authenticated master, open
Reviewed roles, select the target and role, and request a test=True preview.
Review the raw result, type the exact target and approve within three minutes.
A token is single-use and bound to the browser session, target and role.
After apply, preview again and check the application separately.

The isolated synthetic acceptance demonstrated one managed HTML file change,
followed by seven states with zero changes. This is evidence of that scoped
lab test, not a guarantee for arbitrary SLS files. Review state contents and
pillar targeting before granting a role. Native minion transport only is
supported by this control. Failed or timed-out applies may have partially run.
