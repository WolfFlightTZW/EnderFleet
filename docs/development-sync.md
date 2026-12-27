# Private snapshot synchronization

Keep full development history in its protected repository. Export only
reviewed portable changes to the separate private snapshot. Never merge raw
development history or copy live configuration, credentials, host identifiers,
screenshots or operational logs.

1. Verify the destination is the approved private repository and the local
   snapshot branch is clean and current.
2. Review the intended source diff and synthetic fixtures. Scan changes for
   secrets, private addresses, names and local paths.
3. Update the changelog, compatibility and user documentation. Run tests and
   an isolated clean-install smoke check.
4. Review the staged diff, commit the coherent snapshot and push normally.
   Never force-push. Verify private visibility and matching remote HEAD.
5. Stop on unexpected remote changes, scan findings or a visibility mismatch.

Public release requires separate owner approval and a controlled release
process. The private snapshot is not automatically published.