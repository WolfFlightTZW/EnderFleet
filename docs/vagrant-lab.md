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
Deployment requires a locally registered box. An existing project without
a verified identity marker blocks execution. A successful deployment records
its UUID under the project. Reconcile checks identity without creating a VM.
Standby requests ACPI shutdown and checks for poweroff. If shutdown fails,
inspect the guest manually. No forced shutdown or deletion is supported.

This is a local review prototype. Provider commands are injected in tests.
Live VirtualBox deployment, guest enrollment, Salt role convergence and
independent client verification remain acceptance gates. The generated
Vagrantfile uses the provider's default networking. Review and isolate the
provider host before any live trial. Preserve disks and inspect partial
projects after errors. No automatic cleanup is performed.