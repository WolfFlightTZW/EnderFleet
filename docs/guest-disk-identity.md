# Guest disk identity

The optional Linux helper records a reviewed disk's canonical path, inode,
owner, filesystem UUID and type, mount and filesystem root, VM UUID and launch
argument digest. It rejects changes to any recorded field. Device numbers are
excluded because they can change across boots. A missing filesystem UUID fails
closed. Enrollment must be independently reviewed before recovery uses a record.

The unit test simulates device renumbering and rejects filesystem, file and VM
identity changes. This helper is not yet connected to automatic provider recovery.
It does not prove disk contents are unchanged or replace an image manifest,
backup, or a verified provider lifecycle. No reboot is required for the test.
