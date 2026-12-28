# Local Vagrant review prototype

Install Vagrant and VirtualBox separately under your own policy. Register the
approved box locally first. The adapter never installs providers or fetches boxes.
Use an isolated provider host and an empty, dedicated lab root. Configure
`ENDERFLEET_VAGRANT_CONFIG` with a protected JSON file, for example

~~~json
{"root":"/absolute/lab-root","guests":{"demo-guest":{"provider":"virtualbox","box":"example/box","cpus":1,"memory_mib":2048}}}
~~~

Open **Vagrant lab**, select a declared guest and operation, then preview.
Type the exact name and approve within three minutes. Tokens are single-use
and bound to the session, blueprint, observed identity and operation.
Deployment requires a locally registered box. An incomplete project blocks normal execution. A separate recovery review can
record identity only when the project template, provider UUID, resources and
loopback forward match. Inspect ambiguous projects manually. A successful deployment records
its UUID under the project. Reconcile checks identity without creating a VM.
Standby requests ACPI shutdown and checks for poweroff. If shutdown fails,
inspect the guest manually. No forced shutdown or deletion is supported.

This remains a local review prototype. A Windows VirtualBox lab verified
single-guest creation, identity recovery, reconcile and graceful poweroff.
The first deployment returned an uncertain outcome before writing the
identity marker. A scoped recovery verified the project and UUID. Resume
returned an uncertain result and the guest subsequently powered off, so
stable resume is not yet accepted. Guest Salt enrollment, role convergence
and independent client verification are still pending. No automatic cleanup
is performed. Inspect partial projects and preserve disks after errors.
## Optional local WSL to Windows bridge

For a controller running inside WSL on the same Windows provider machine,
set ENDERFLEET_VAGRANT_WINDOWS_WSL=1. The project root must be an existing
directory under /mnt/<drive>/ on that machine. The bridge invokes fixed local
VirtualBox and Vagrant executable paths via Windows PowerShell. It requires
WSL interop and the standard installation locations. It does not grant access
or install tools. Windows and WSL must run as the same authorized operator.
Use a dedicated lab root with restricted Windows ACLs. The box version defaults
to 0; set box_version explicitly for other registered versions. Inspect the
actual provider inventory before approval. A deployment intent is written before launch. Recovery requires matching intent,
template, UUID, resources and loopback forwarding. A failed deployment can leave a
partial project; inspect it before any manual cleanup.