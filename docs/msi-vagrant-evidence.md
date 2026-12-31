# Reviewed Vagrant acceptance

A bounded private lab run used a previously verified Debian 13.8
Packer-built VirtualBox box through the reviewed EF guest routes. The
NAT-only and isolated internal-network variants each passed Salt apply,
zero-change repeat, HTTP verification and exact owned cleanup. A missing
`curl` executable caused an independent probe to fail; a Python HTTP
probe verified the service. The original inventory was preserved.

The internal-network test establishes the single-guest provider path.
It does not establish a multi-node cluster or automatic recovery.

## Native Salt prerequisite investigation

The signed repository index succeeded after correcting requisite
ordering and refreshing distribution dependencies as well as the Salt
index. A subsequent package configuration failed because the master
attempted to bind its private address before the network state ran.
The staged dependency fix orders network activation before package
installation. The next attempt reached EF's convergence check and
failed. The precise nonconvergent state was not recorded.

An owned VM remained after that failure. Its UUID and Vagrant project
were checked before removal. The original VM registrations, shared
inventory, owned project directories and test processes were checked
after cleanup. No production guest was changed.

The staged compiler now preserves multiple requisite parents and has a
regression test. A further staged cleanup fix tracks the reviewed VM
before apply, including failed applies. These changes do not establish
live K3s workload, beacon/reactor repair or automatic recovery.
Those tests remain pending.
