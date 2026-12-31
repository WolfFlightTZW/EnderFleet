# EnderFleet

The Salt-powered infrastructure control plane.

This v0.2 community development alpha provides an authenticated local Salt
console, discovery and state evidence, reviewed minion roles, and opt-in
local lab provider controls. Provider and recovery coverage varies by route.
Read the [capability matrix](docs/compatibility.md) before connecting targets.
The alpha is intended for isolated evaluation.

## Verified clean-room mini-lab

A fresh Windows 11 laptop with Ubuntu 24.04 on WSL2 ran an independent
Salt 3008.7 controller from the GitHub candidate checkout. Separately
configured native-minion and Salt-SSH endpoints in one isolated distro
passed actual EnderFleet ping and grain queries. An authenticated reviewed
synthetic state preview and apply succeeded, followed by a zero-change
repeat preview. All 20 tests passed. The lab did not depend on a production
controller. This is a single-distro transport test, not proof across separate
physical hosts or of provider execution and full command parity.

## Quick start

Read the [beginner prerequisites](docs/getting-started.md#fresh-ubuntu-and-wsl-setup)
before running these commands, particularly on Ubuntu or WSL.

Use Python 3.11 or later on a trusted machine. From this directory

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python app.py
```

Open http://127.0.0.1:8765 and create the local administrator password.
The default Salt configuration directory is ~/.config/salt. Set
`ENDERFLEET_SALT_CONFIG` to select another directory. Salt CLI tools must
already be installed and configured to use live ping. The default app does
not provision credentials, accept keys, or install Salt. For an offline
example use `examples/salt` as the configuration directory. Its roster
contains synthetic entries only. Do not run a ping against the example.

Set `ENDERFLEET_AUTH_DIR` to keep the password hash and session key in a
protected directory outside the checkout. The default is
~/.config/ender-fleet-alpha. Bind remains loopback-only. See
[security](docs/security.md), [architecture](docs/architecture.md),
[recovery findings](docs/recovery.md), and [alpha scope](docs/scope.md).

## Walkthrough

[Watch the EnderFleet alpha walkthrough](https://youtu.be/FjkAcJFRxOc) ·
[Architecture notes](docs/architecture.md)

The video uses an advanced development lab. Some provider, Windows and
recovery workflows shown are outside the portable alpha candidate.

## Release status

The v0.2 development alpha is intended for isolated evaluation on a trusted
local controller. It is not production-ready. The operational demonstration
includes integrations beyond this portable candidate. See the
[release notes](docs/release-notes.md), [security boundaries](docs/security.md)
and [contribution guide](docs/contributing.md) before connecting real targets.

Northern Wolf Digital originated EnderFleet to make Salt-managed infrastructure
more visible, reproducible and recoverable.

## Support

[Buy me a cup of coffee](https://bit.ly/4aj3irA) if you would like to contribute.

## License

Licensed under Apache License 2.0. See LICENSE, NOTICE and [dependency notices](docs/licenses.md).

See [roadmap](docs/roadmap.md), [coverage testing](docs/coverage-testing.md),
[development sync](docs/development-sync.md) and [changelog](CHANGELOG.md).
[Discover existing](docs/discover-existing.md) is a read-only inventory and role-suggestion prototype. Readiness and grain views are read-only. Standalone Salt-SSH does not require
a running master daemon. Provider workflows require explicit local configuration and vary in verification.

See [Reviewed minion roles](docs/reviewed-roles.md) for first-time registration and approval semantics.


[New to Salt? Start here / Connect your existing environment](docs/getting-started.md) · [Compatibility](docs/compatibility.md)
