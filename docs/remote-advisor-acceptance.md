# Remote advisor acceptance

The operational portal can select an existing Ollama model on an enrolled
inference host over a loopback-only SSH forward. The controller does not need
to run inference or store model weights. The SSH route uses the enrolled
identity and strict host-key checking. Model discovery and inference use the
same host binding. No model is downloaded or silently substituted.

The portable alpha does not provide this operational portal integration.
Availability depends on the configured host, its running Ollama endpoint,
the registered provider and current capacity. A selectable model does not
guarantee a complete executable proposal.

## Bounded verification

An independent authenticated browser session selected a remote model and
produced a proposed web-server plan. The browser displayed the Salt state and
enabled the exact provider review. The local model's response was brief, so
this is not a general recommendation-quality guarantee.

A separate reviewed disposable guest used the observed package and service
declarations. The provider enrolled it in the shared inventory, Salt ping
succeeded, and an HTTP probe returned the expected service page. A repeat
state preview showed zero changes. The guest was stopped and removed through
the reviewed lifecycle, and the inventory returned to its baseline.
An earlier apply exposed an inventory-directory permission mismatch, which
was corrected and tested before the successful run.

These checks do not establish support for every host or workload. In
particular, creating a new fleet on a host still requires a verified provider,
bootable image, resource policy and an approved registration. Cloud advisor
quota and credential readiness are separate checks.
