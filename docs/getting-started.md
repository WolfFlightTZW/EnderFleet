# Getting started

For practical examples of centralized investigation and scoped maintenance,
see [troubleshooting from the control plane](centralized-troubleshooting.md).

## Verified mini-lab

A fresh Windows 11 laptop running Ubuntu 24.04 on WSL2 used an independent
Salt 3008.7 controller and the GitHub candidate checkout. Native-minion and
Salt-SSH endpoints were configured separately inside the same isolated distro.
Both passed real EF ping and grains. Authenticated synthetic state preview,
apply and a zero-change repeat preview passed, along with all 20 tests.
No production controller was required. Separate physical hosts, provider
execution and full command parity remain outside this test.

## New to Salt

A master sends commands to accepted minions. Salt-SSH instead connects using
SSH and an existing roster. Grains describe a machine, pillars provide targeted
configuration, and states describe desired resources. Start with a disposable
node. Install Python and Salt using the official Salt installation guide, then
follow the README setup. Run test.ping first. Review a registered state with
test=True before approving application. Repeat the preview to check convergence.
Keep a backup and review a corrective state for rollback.

## Already using Salt

Select the existing configuration with ENDERFLEET_SALT_CONFIG. Ensure the
controller can read its roster and accepted minion IDs. Configure CLI access
and existing trust independently. Add only reviewed SLS names to the
operator-owned role registry described in [reviewed roles](reviewed-roles.md).
No keys are accepted automatically. See [compatibility](compatibility.md) for
limits. Use readiness and discovery to diagnose missing configuration.

## Fresh Ubuntu and WSL setup

Install Python 3.11 or newer, Git and the distribution's Python venv package
before following the README. On Ubuntu, for example:

    sudo apt-get update
    sudo apt-get install python3-venv git

Salt is a separate prerequisite for live transport. Ubuntu's default package
sources may not contain salt-master, salt-minion or salt-ssh. Follow the
[official Salt DEB installation guide](https://docs.saltproject.io/salt/install-guide/en/latest/topics/install-by-operating-system/linux-deb.html)
for the repository signing key, source, supported release pin and packages.
Install salt-ssh for SSH transport. Install salt-master and salt-minion only
when testing native minions. Review service startup and network binding before
installing packages on an existing host.

For an isolated native-minion lab, configure separate master and minion
directories, key/cache/socket roots and loopback ports before starting either
service. Verify the pending public-key fingerprint against the minion and
accept only that exact ID. Use salt-key and salt with the same -c directory.
For Salt-SSH, configure a roster, a dedicated SSH identity and a verified
known_hosts entry in the account running the controller. The SSH server must
provide SFTP for Salt's thin transfer. Configure ssh_options in the selected
master config to point at the verified known_hosts file if it is not the default.

WSL may share the host network namespace across distributions. Check ports
before starting services and bind the lab master and SSH daemon to loopback.
In the clean-room WSL test, transient systemd units did not persist between
WSL invocations; a bounded foreground invocation kept the lab alive through
the acceptance checks. Stop only the lab services when finished.
