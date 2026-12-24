# Development

Use Python 3.11–3.14. Install the `orbit-storage` contract and `orbit-storage-s3` sibling
checkout before installing this project:

```bash
python -m pip install -e ../orbit-storage -e ../orbit-storage-s3 -e '.[dev]'
```

Run the default fake-backed checks from this repository:

```bash
python -m pytest --cov=orbit_storage_ibm --cov-report=term-missing
python -m ruff check src tests scripts
python -m ruff format --check src tests scripts
python -m mypy
python -m build
python scripts/check_package.py dist
python -m pip_audit --skip-editable
```

The CI matrix runs these checks on Python 3.11–3.14. Tests do not require IBM credentials or live
services. They establish adapter configuration and composition behavior, not IBM IAM policy,
regional endpoint correctness, account compatibility, or service availability. Keep live tests
opt-in and use a dedicated non-production bucket with synthetic content.

## Release readiness

Before publishing a release, review this evidence for the exact source revision and dependency set:

- Require the hosted Python 3.11–3.14 matrix, dependency audit, wheel/sdist build, and package
  inspection script to pass on the release commit. Verify the built artifacts contain the expected
  modules and metadata; editable checkout results alone do not validate packaging.
- Check the supported `orbit-storage-s3` and `aiobotocore` ranges together. This adapter delegates
  object operations, multipart handling, streaming, pagination, and normalized errors to the S3
  package, so retain compatibility evidence for both packages and avoid claiming independent S3
  behavior here.
- Preserve deterministic coverage for endpoint and signing-region validation, HMAC credential
  injection/redaction, dependency composition, client ownership, and delegated object-store
  behavior. These tests do not verify IBM IAM, regional endpoint availability, or IBM COS account
  differences.
- Review least-privilege bucket/object actions and ensure HMAC secrets are injected from a secret
  manager. Confirm the HTTPS endpoint and signing region match the target bucket. Bucket creation,
  OAuth API-key flows, retention, versioning, and IAM policy provisioning are outside this adapter.
- Verify README and operations docs distinguish fake-backed checks from IBM service evidence and
  do not imply a live account or stable API. The package remains unpublished alpha unless release
  metadata is deliberately changed.
- If optional live validation is performed, use a dedicated non-production bucket, synthetic data,
  and credentials scoped to that bucket. Never use production storage for release testing.

## Change expectations

Keep S3-compatible upload, read, pagination, and error behavior in `orbit-storage-s3`. Test IBM
configuration and HMAC injection locally with fakes. If a change requires different provider
semantics, document the contract gap and update the ADR before adding a second implementation.
CI builds and inspects both archives, then installs each into a separate temporary target without
resolving dependencies and verifies imports from both. Include package build and artifact
inspection in release changes.
