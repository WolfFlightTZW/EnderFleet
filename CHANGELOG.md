# Changelog

## Unreleased · private alpha

### Added
- Portable read-only Salt console and synthetic provider inspection.
- Apache 2.0 licensing and getting-started/compatibility guides.
- Registered native-minion role previews and explicit single-use apply approvals.
- Read-only controller readiness and grain selection for discovered Salt targets.
- Grain filtering offers observed values and matching counts, with a fleet return link.
- Coverage feedback templates, post-alpha roadmap and private sync guide.

### Changed
- The local entry point uses loopback port 8765.
- Setup guidance distinguishes Salt-SSH from a native master.

### Fixed
- Target validation rejects unknown grain-query targets.

### Verified
- Local authentication, discovery and bounded grain parsing tests.

### Known limitations
- Live provider execution and full console parity are outside this portable alpha.
- Cross-provider and controller migration and independent-volume attachment
  remain unverified. Other controller operating systems need acceptance tests.
- No public network deployment is supported.
