# Sequential acceptance evidence

## Direct VMware Workstation

Workstation 26.5.0 ran two isolated Debian guests converted from a verified cached lab image with vendor disk tooling. Salt-SSH ping succeeded on both. PostgreSQL returned SELECT 1 and the file checksum matched. Both repeated role applications had zero changes. Graceful stop/start retained both provider identities and restored ping. Exact owned disposable guests were removed; the provider reported zero running VMs. This proves direct VMware tooling and Salt-SSH, not Vagrant VMware integration or portable EF provider execution.

The first OVF conversion failed on the VirtualBox hardware type. Vendor disk conversion succeeded. VMware Tools was unavailable, so the guest's own authorized shutdown was used.

## VMware ISO builder

Packer 1.16.3 and VMware plugin 2.1.7 validated the template. The first unattended attempt could not reach its HTTP preseed endpoint from the guest. A second reached the installer but stopped at the user full-name prompt. An appended initramfs archive was not visible at the expected path. A single initramfs archive with the preseed inserted before its trailer and an explicit file argument succeeded.

The final build completed in 3 minutes 58 seconds, connected over SSH, verified noninteractive sudo and Python, and shut down. Two distinct VMware VM identities were created from the built disk. Their cloned SSH keys and machine IDs required explicit rotation before individual enrollment. Both passed strict SSH and Salt-SSH ping. PostgreSQL and file roles were previewed and applied. The database returned SELECT 1 and the file hash matched. Repeat test=True returned zero changes for all five state entries. Both guests shut down and were removed by exact owned VMX path. VMware reported zero running VMs.

This acceptance used Packer, vendor tooling and Salt-SSH directly. It does not prove the portable EF provider UI performed these operations. The built image contains lab access configuration and remains private.

## NoCloud and direct QEMU

The official Debian 13 genericcloud image was checked against its published SHA512SUMS over HTTPS. Two isolated KVM guests used distinct NoCloud instance IDs, SSH host keys, and 12 GiB thin overlays, with one vCPU and 1 GiB RAM each. SSH was restricted to loopback and pinned to independently obtained guest keys.

Initial launches exposed console stdin lifetime and first-boot reboot issues. The corrected launcher kept QEMU independent of the SSH console and handled the cloud-init reboot. Both Salt-SSH pings passed. Database and file role previews and applications passed, PostgreSQL returned SELECT 1, and the file SHA256 matched. All five repeated state entries reported no changes. Guest shutdown was observed on the serial consoles before releasing the exact owned QEMU processes. The two loopback listeners closed.

This proves direct QEMU and NoCloud, not libvirt or portable EF UI execution.

## Puppy Linux

### Initial unsuccessful attempts

TrixiePup64 Wayland 11.4, Linux 6.12.74, booted with one vCPU and 1536 MiB RAM. The frugal savefile was loaded on subsequent boots. The initial first-boot keyboard prompt was resolved by providing a keymap in the persistent overlay. A verified Debian OpenSSH package and its required runtime library were prepared for a key-only isolated test. The guest reported sshd startup success, but no IPv4 address was observed and the loopback-forwarded SSH connection timed out. DHCP and a scoped static-address attempt did not establish connectivity.

SSH, Salt-SSH, native minion enrollment, state application and post-reboot management were not verified. No successful Salt compatibility claim is made. The exact owned QEMU process was stopped and its loopback listener closed. Test artifacts remain private for diagnosis. The follow-up below records the successful corrected test. Do not assume Debian compatibility implies Puppy package or service compatibility.

### Isolated Packer and Salt-SSH follow-up

The corrected TrixiePup64 11.4 Packer build completed in 2m22s with QEMU TCG, one vCPU and 1536 MiB RAM. A separate cold boot of the output using a disposable snapshot accepted strict, pinned key-only SSH. The guest reported Linux 6.12.74 and Python 3.13.5. Salt-SSH test.ping returned true, a synthetic file preview reported a new file, apply succeeded, and the repeat preview returned true with no changes.

The guest's asynchronous firewall startup, OpenSSH's absolute-path requirement, the distribution's TCP-wrapper deny rule, and non-root ownership in a host-created ext4 savefile were separate failure points. The recipe now waits for the active firewall chain, inserts a gateway-scoped SSH rule, preserves hosts.allow with an sshd-only gateway exception, and sets root ownership in the savefile. StrictModes and password denial remain enabled. The original packet capture alone did not establish the final cause of all failures.

This is a local QEMU/TCG Packer and direct Salt-SSH proof. Portable EF provider execution, other Puppy variants and VMware/VBox acceptance remain unverified. The boot requires the matching kernel and initrd. Image host keys must be rotated and independently pinned before using separate clones. The test used an owned disposable snapshot and bounded runtime.

### Experimental native minion

The official Salt 3008.6 Linux x86_64 onedir release was checked against its published SHA512. Puppy is absent from the [Salt support matrix](https://docs.saltproject.io/salt/install-guide/en/latest/topics/salt-supported-operating-systems.html), so this is experimental compatibility only. A separate loopback-only master and unique minion key were used. The pending public key was compared in DER form before acceptance. Native test.ping returned true, a synthetic file preview and apply succeeded, and the repeat returned true with empty changes. After a graceful shutdown and cold boot the rc.local hook started the minion and ping returned true again. The first post-accept ping needed a restart of the isolated master to reload its key cache. An early post-boot ping timed out before the minion connected.

The runtime and configuration occupied about 237 MiB in the guest. The guest had about 478 MiB available during the test; this is a whole-guest measurement. The test used a 1536 MiB guest and an isolated writable overlay. Native startup uses Puppy's rc.local, not systemd. This does not establish vendor support or a general-purpose persistent service supervisor.

## Vagrant VMware

The upstream [issue 177](https://github.com/hashicorp/vagrant-vmware-desktop/issues/177) reports Workstation 26 detection failure. The [proposed fix](https://github.com/hashicorp/vagrant-vmware-desktop/pull/182) was open at review, with changes to registry-view selection, network-library lookup, SYSTEM identity and vmrest architecture. The released utility was not demonstrated with this Workstation version. Do not fabricate legacy registry aliases or downgrade the hypervisor. Review and test an official released fix in an isolated lab before declaring compatibility.

## Earlier portable QEMU prerequisite check

An isolated authenticated Flask test client reached the direct-provider page (200). Unauthenticated preview returned 401. The configured QEMU deploy preview returned 503 without creating a project. The underlying error was FileNotFoundError for virsh. This environment also lacks /dev/kvm. The current adapter requires a libvirt session and defines a KVM domain. Direct QEMU/TCG acceptance therefore does not establish EF deploy, reconcile, standby or restart acceptance. Run those operations on an explicitly configured libvirt/KVM lab with a verified cloud image. The route deliberately exposes no destroy operation.

## Portable libvirt and Workstation acceptance

An isolated authenticated EF instance deployed one KVM guest from a pinned
cloud image. Salt-SSH ping, file/service preview and apply, independent HTTP
SHA256 verification, zero-change repeat, synthetic file drift and repair all
passed. Reconcile retained the same UUID. Managed-save resume lost guest
network connectivity. A separately performed cold start retained the UUID and
restored the HTTP checksum. EF detached the stopped registration while
preserving the disk and base. Only the owned test project was then removed.
The adapter now reports saved memory and refuses to discard it on detach.
The SSH helper was adjusted for the tested Salt/Python runtime. Verify other
versions before use.

Workstation full clone created a distinct disposable VM. BIOS UUID was empty
until first power-on, so the original deploy returned an unverified result.
After checking the exact owned project, first boot and identity recording were
performed separately. EF then verified start, reconcile, graceful standby,
resume and another reconcile with the same UUID. Native VMware deletion of
the exact stopped clone succeeded. No running VM or test listener remained.
The corrected first-boot route is fixture-tested; portable VMware guest
enrollment, role application and client verification remain unverified.
The temporary MSI folder was retained for evidence and tooling review.
