# Background monitoring

The optional worker runs independently of the browser. Start it under a
supervisor using the same authorized Salt configuration and a private database.
No worker starts automatically, and it never applies states. Example:

```sh
python -m poll_worker --config /path/to/salt --policy /path/to/policy.json --database /path/to/checks.sqlite
```

Set `ENDERFLEET_POLL_DB` on the web process to the database path. The
Background monitoring page reads stored observations only. Use a private
directory owned by the operator. Example policy:

```json
{"workers":2,"fleet":{"reachability":60,"service":300,"file":900,"updates":3600},
 "devices":{"web-01":{"standby":false,"intervals":{"service":300},
 "states":{"web-service":{"kind":"service","service":"nginx"}}},
 "batch-01":{"standby":true}}}
```

Only explicitly listed, unambiguous enrolled targets are queried. Device and
state intervals override fleet defaults. One query per host can run at once,
with a global cap of four, jitter, and failure backoff. Standby targets are
skipped. Stored checks show actual/desired, checked time, next due time,
freshness and errors. File probes require an absolute path and expected SHA-256.
Update probes report counts, not approval to install. Unsupported checks remain
unknown. A missing file or failed transport is not a verified drift result.

For native minions, optionally pass `--beacon-socket` with the authorized
master event socket directory. Only enrolled policy targets and supported event
types are recorded, without payloads. Events are hints, not remediation
authority. Configure the beacon separately through reviewed Salt states. The
worker reads policy at startup; restart it after changing policy. No reactor,
automatic repair, or production rollout is enabled by default.

Run one worker per database. This initial implementation has no distributed
locking, automatic service installation, or resource-pressure attribution.
Review query cost and begin with a small lab allowlist. Stop the worker before
changing its policy, then restart and check freshness. Retain the database
according to your own retention policy.
