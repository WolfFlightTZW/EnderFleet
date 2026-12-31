# Troubleshoot from the control plane

Start with a question, identify the exact target, select a read-only query,
review its scope, run it, and verify what the result actually establishes.
The controller can collect evidence without an interactive login to each
server. Use an authorized target and a bounded time range.

## Example: investigate crawler activity

In an operational console with exact-command support, select
`example-web` and review a read-only log query for a short time window.
Prefer structured fields such as timestamp, request path, status and
user-agent. Filter and summarize on the controller when practical. Avoid
printing cookies, authorization headers, query strings or customer data.

For example, a sanitized result might show a request at a particular time,
path `/guide`, status `200`, and an agent claiming to be a crawler. An
agent string is a claim. Verify the source against the crawler operator's
published verification procedure before attributing the request. Crawling
does not establish indexing. For Google, use Search Console URL Inspection
separately to investigate indexing status.

The same workflow applies to service health or recent error logs. Check the
target, time window and return code before drawing conclusions. Restrict
output to the fields needed for the question.

## Example: patch a matching group

1. Identify the desired OS or role grain and inspect the actual matching
   device IDs. Review exclusions, unreachable devices and unexpected matches.
2. Select the approved targets and the reviewed maintenance state. Preview
   changes and dependencies. Check the reboot policy, maintenance window,
   workload health and recovery plan before authorizing execution.
3. Execute the approved scope, inspect each Salt result and verify package
   versions and workload health. Where a reboot is required and authorized,
   verify the changed boot identity, running kernel and service recovery.
   Record failures and devices still awaiting reboot.

## Version boundary

The operational console can offer reviewed exact commands and coordinated
maintenance. This portable alpha exposes bounded read-only queries and
registered reviewed state operations. Its query console does not run arbitrary
log-search shell commands. Resolve grain matches to explicit reviewed IDs
using the available discovery workflow. Controller scheduling requires a
separately configured worker, and reboot scheduling is not enabled. See
[maintenance schedules](orchestrator-schedules.md) and the
[compatibility matrix](compatibility.md).
