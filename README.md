# EnderFleet

The Salt-powered infrastructure control plane.

This private alpha snapshot provides a local authenticated
inventory and ping interface for a selected Salt configuration. It also
contains reusable planning and validation components for future provisioning
and recovery integration. It does not deploy infrastructure from the UI. Reviewed minion roles can apply explicitly registered states.

## Quick start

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

## Support

If this helps you, consider buying the maintainer a cup of coffee.
An optional donation link will be added after verification.

## License

License selection and dependency attribution review are pending. No license
grant is implied by this private preview.

See [roadmap](docs/roadmap.md), [coverage testing](docs/coverage-testing.md),
[private sync](docs/development-sync.md) and [changelog](CHANGELOG.md).
Readiness and grain views are read-only. Standalone Salt-SSH does not require
a running master daemon. Full provider workflows remain outside this alpha.

See [Reviewed minion roles](docs/reviewed-roles.md) for first-time registration and approval semantics.


[New to Salt? Start here / Connect your existing environment](docs/getting-started.md) · [Compatibility](docs/compatibility.md)
