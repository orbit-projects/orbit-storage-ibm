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

The CI matrix runs these checks on Python 3.11–3.14. The default tests use fake sessions and do not
require IBM credentials or live services. They establish adapter configuration and composition
behavior, not IBM IAM policy, regional endpoint correctness, account compatibility, or service
availability.

## Opt-in IBM COS integration test

The integration test sends real requests through the IBM HMAC signer and delegated S3 adapter. Use
an existing, disposable bucket and an object prefix dedicated to this check. Set:

| Variable | Purpose |
| --- | --- |
| `ORBIT_IBM_COS_TEST_ENDPOINT` | HTTPS S3-compatible endpoint for the bucket's region. |
| `ORBIT_IBM_COS_TEST_REGION` | Signing region matching the selected endpoint. |
| `ORBIT_IBM_COS_TEST_BUCKET` | Existing bucket dedicated to integration checks. |
| `ORBIT_IBM_COS_TEST_PREFIX` | Object-name prefix reserved for the test. |
| `COS_HMAC_ACCESS_KEY_ID` | HMAC access key for the service identity. |
| `COS_HMAC_SECRET_ACCESS_KEY` | HMAC secret for the service identity. |

Grant the identity only the object create, read, list, and delete actions required under the test
scope. The test does not create or remove buckets. It writes one uniquely named object, checks its
streamed contents and metadata, lists and deletes it, and attempts a missing-object read. Cleanup
deletes the object after failures that occur after a successful upload. Never target production or
shared storage.

```bash
python -m pytest -q tests/integration/test_ibm_live.py
```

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
