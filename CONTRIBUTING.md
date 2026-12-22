# Contributing to Orbit Storage IBM

Read the [architecture](docs/architecture/overview.md), [operations](docs/operations/README.md),
and [security](docs/security/overview.md) guides before changing behavior. Keep provider-neutral
contracts in `orbit-storage`, shared S3-compatible transfer behavior in `orbit-storage-s3`, and
IBM-only endpoint or credential behavior in this repository.

Use Python 3.11–3.14. Check out `orbit-storage` and `orbit-storage-s3` as sibling repositories,
then install the checkouts and development tools:

```bash
python -m pip install -e ../orbit-storage -e ../orbit-storage-s3 -e '.[dev]'
```

Run tests with deterministic fakes. Tests must not require IBM credentials, live services, or
billable resources. Document any caller-visible IBM behavior and update an ADR if the package
boundary or authentication model changes. Include actual validation results in pull requests.
Never commit HMAC keys, account identifiers, secret values, local environments, or build output.

Contributions are licensed under Apache-2.0.
