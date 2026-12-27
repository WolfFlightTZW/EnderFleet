# Test and feedback guide

Open an issue for a question or observation even if you have no pull request.
Use the [compatibility matrix](compatibility.md) to identify the tested scope.
Mark each result verified, limited or planned and explain the evidence.

We welcome tests of additional Salt controller operating systems, clean
installation, Salt-SSH and conventional minions, provider adapters,
idempotence and isolated disaster recovery. Cross-provider and controller
migration are planned and need independent acceptance. Include exact versions,
transport and provider, a minimal reproduction, expected and actual behavior,
and sanitized output. Where appropriate include test=True, approved apply,
repeat zero-change results and application/client checks. State any limits.

Never attach credentials, private keys, raw infrastructure logs, personal
paths or private topology. Use synthetic fixtures. Review proposed changes
before applying them to any real system. See [contributing](contributing.md)
and [security](security.md).
