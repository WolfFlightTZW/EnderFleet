# Windows Server unattended acceptance

An isolated Server 2025 Datacenter Evaluation build reached unattended boot,
pinned SSH, native Salt enrollment, and repeatable base and service states.
The A–C sequence passed twice on independently keyed guests. This is bounded
operational evidence, not a claim of general Windows provisioning support in
the portable console.

| Stage | Observed result |
| --- | --- |
| A | Official evaluation VHDX copied, Panther answer file applied before first boot, key-only SSH verified |
| B | Salt 3008.6 minion verified against a 3008.7 master, base file state applied and repeated with zero changes |
| C | Print Spooler deliberately stopped on the disposable guest, Salt restored it, independent service check and zero-change repeat passed |
| D | Blocked at VMware nested virtualization power-on, which reported virtualized VT-x/EPT unsupported |
| E | Not tested, because Hyper-V could not be exposed |

The second guest and its Salt key were removed. The first working guest and
its A–C snapshots were retained for further authorized testing. The full A–E
clean-baseline repeat was not performed. No physical host security settings
were changed.

## Procedure and boundaries

Use the official [Windows Server evaluation media](https://www.microsoft.com/en-us/evalcenter/evaluate-windows-server-2025).
Apply the answer file to a fresh offline copy of the Windows volume under
Panther before its first boot. The [Windows Setup automation guide](https://learn.microsoft.com/en-us/windows-hardware/manufacture/desktop/windows-setup-automation-overview)
describes configuration passes. A pre-applied image may already have
completed earlier passes.

Generate unique host and account keys per guest. Protect the answer file and
bootstrap material, restrict SSH ingress, and remove cached answer material
after setup. Verify the host key before connecting. Install Salt from the
[official Windows guide](https://docs.saltproject.io/salt/install-guide/en/latest/topics/install-by-operating-system/windows.html)
and verify its signature. Match the minion public key before accepting its
exact ID. Preview and apply only reviewed states for that target.

The tested orchestration boundary was a VMware provider launch and a native
Salt master using an isolated SSH forward. Offline image preparation and
waypoint snapshots were acceptance-harness operations. Portable Windows
deployment, nested Hyper-V, and a nested Linux child were not verified.
A future nesting test needs a provider that exposes virtualization extensions
to the outer guest. Verify that exposure before enabling the role. Do not
change physical-host security settings as part of this procedure.
