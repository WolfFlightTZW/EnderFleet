## Native Salt fixture acceptance

An isolated Salt 3008.7 master and minion used fresh keys, private runtime
directories, loopback ports, a transient user service and a synthetic file.
The native service beacon emitted a real event. A fixed-target reactor
returned a test=True file preview without changing the file. Defer and
recommended left both faults unchanged. Active immediate repaired only the
selected service or file, and repeat previews returned zero changes.
A one-second scheduled job rechecked the condition and verified the file.
Seven policy audit records were collected. No operational master was used.

The first failed job (redacted fixture target, SLS service_role, revision r1)
returned result=false, changes={}, with a TypeError in the custom service
adapter: status() received two positional arguments. A second job returned
result=false and "Service ... failed to start". The transient user unit had
been unloaded after stopping. The adapter was corrected to accept the Salt
status signature and recreate only the uniquely named transient unit. The
subsequent service status and zero-change preview passed. The original
private job logs and user journal remain protected locally.

The separate Salt-SSH fixture used a key-pinned loopback server and checked
service.status and a bounded journalctl query. Its SSH transport and journal
command returned 0; the nonexistent fixture service correctly returned false.
The fixture required an SCP compatibility shim for the test server. This
does not establish production SSH compatibility or system-wide service
management. The native service used a restricted custom execution module.
No production reactor or scheduled worker is enabled by these tests.

The diagnostics page checks one enrolled target and one validated service,
and returns service status and a bounded journal excerpt. Logs can contain
secrets. Keep access restricted and review before sharing. Historical
summaries require an operator-owned evidence directory and a trusted writer.
Timeouts and malformed returns are inconclusive. Inspect the Salt job and
device journal and verify actual service status before retrying.

The first failed Salt job's protected
minion log retained the TypeError. The second failure was observed in the structured return and user
journal. The second raw fixture directory was removed during cleanup, so
its full log is no longer available. The successful run used a restricted
service adapter and a user-level transient unit, not a production daemon.

An additional unattended fixture run verified the exact transient service
with zero browser requests. A failed preliminary preview returned a list
containing 'No matching sls found' because the fixture had not yet written
the service SLS. The SLS was staged before injection in the successful run.
A repeat can also encounter Salt's per-minion state lock; wait for completion
and inspect the job instead of assuming success.
