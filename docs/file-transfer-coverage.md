# Reviewing an SSH file-transfer server

An SSH file-transfer plan can install rsync and the OpenSSH server and ensure
the SSH service is running. Review the actual package and service states before
applying. Rsync over SSH does not require a separate rsync daemon.

In a bounded disposable-guest check, the reviewed base states applied, a
repeat reported no changes, and a synthetic file transferred over pinned SSH
with its contents verified. The owned guest was removed. This proves the base
transfer path for that image and provider only.

Controller-only ingress and updates-only egress require separate enforcement.
An SSH service or a private management forward alone cannot prove either
restriction. The current new-guest path reports these requirements as gaps when
recognized and prevents a complete-plan claim. Review network policy and test
allowed and denied paths independently before treating a restricted design as
ready. Repository-only egress also needs a verified enforcement mechanism for
the target's actual repositories and name resolution.
