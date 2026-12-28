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

TrixiePup64 Wayland 11.4, Linux 6.12.74, booted with one vCPU and 1536 MiB RAM. The frugal savefile was loaded on subsequent boots. The initial first-boot keyboard prompt was resolved by providing a keymap in the persistent overlay. A verified Debian OpenSSH package and its required runtime library were prepared for a key-only isolated test. The guest reported sshd startup success, but no IPv4 address was observed and the loopback-forwarded SSH connection timed out. DHCP and a scoped static-address attempt did not establish connectivity.

SSH, Salt-SSH, native minion enrollment, state application and post-reboot management were not verified. No successful Salt compatibility claim is made. The exact owned QEMU process was stopped and its loopback listener closed. Test artifacts remain private for diagnosis. A future test should inspect the guest's network interface/driver and DHCP results via its console before retrying. Do not assume Debian compatibility implies Puppy package or service compatibility.

## Vagrant VMware

The upstream [issue 177](https://github.com/hashicorp/vagrant-vmware-desktop/issues/177) reports Workstation 26 detection failure. The [proposed fix](https://github.com/hashicorp/vagrant-vmware-desktop/pull/182) was open at review, with changes to registry-view selection, network-library lookup, SYSTEM identity and vmrest architecture. The released utility was not demonstrated with this Workstation version. Do not fabricate legacy registry aliases or downgrade the hypervisor. Review and test an official released fix in an isolated lab before declaring compatibility.
