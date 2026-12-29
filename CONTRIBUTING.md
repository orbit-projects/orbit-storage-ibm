# Contributing to Orbit Storage IBM

Read the [architecture](docs/architecture/overview.md), [operations](docs/operations/README.md),
and [security](docs/security/overview.md) guides before changing behavior. Keep provider-neutral
contracts in `orbit-storage`, shared S3-compatible transfer behavior in `orbit-storage-s3`, and
IBM-only endpoint or credential behavior in this repository.

Use Python 3.11–3.14. Make Orbit Storage and Orbit Storage S3 available from the package sources
configured for development, then install this package's development tools.

Use deterministic fakes for default tests; the opt-in live test requires a disposable IBM COS
bucket and scoped credentials. Document any caller-visible IBM behavior and update an ADR if the package
boundary or authentication model changes. Include actual validation results in pull requests.
Never commit HMAC keys, account identifiers, secret values, local environments, or build output.

Contributions are licensed under Apache-2.0.
