# Salt ownership

New Salt-managed text should identify its source state or template in a
format-appropriate comment. Preserve shebangs, encoding declarations and required
format syntax. Mark only the managed section when ownership is partial.

Do not change signed, checksummed, binary or strict machine-readable content to
add a comment. Record the owner, source and scope in the EF/Salt inventory or
artifact manifest instead. Review existing states before adopting annotations.
This does not authorize bulk changes to running devices.

`salt_ownership.annotate` returns text and ownership metadata. Callers must
persist the metadata in the relevant inventory when inline comments are unsafe.
The beacon configuration generator uses the text annotation. Other generators
and existing managed files require individual adoption and verification.
