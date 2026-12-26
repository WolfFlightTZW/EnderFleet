# Architecture

The local Flask entry point authenticates operators and calls read-only
Salt discovery. Discovery reads the selected local master file, roster and
accepted-key directory without accepting keys or reading private keys.
Ping uses the supported Salt CLI with strict SSH host checking.

Planning primitives under provisioning classify resource lifecycle and
validate dependency order. They are not wired to live mutation endpoints
in this alpha. State examples and pillar examples are under examples.
