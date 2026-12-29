# Changelog

All notable changes to Orbit Storage IBM are documented here.

## [0.1.0a1] - Unreleased

### Changed

- Remove checkout-specific installation commands from public documentation.
- Remove current publication status from public security and development guidance.
- Depend on the collision-free `orbit-projects-storage` distribution; Python imports remain
  `orbit_storage`.
- Document that shutdown drains admitted operations and open download streams through the S3 adapter.

### Added

- Install the built wheel and source distribution into isolated targets and import the installed
  package in CI.
- Added IBM COS endpoint, region, bucket, and HMAC configuration with Pydantic validation.
- Added a thin `ObjectStore` adapter composed over `orbit-storage-s3` so transfer behavior has one
  implementation.
- Added deterministic adapter tests, CI, package-content checks, security guidance, and an
  architecture decision record.
- Added an opt-in IBM COS integration test for streamed object operations and HMAC signing.
- Documented the supported Python 3.11–3.14 range.
