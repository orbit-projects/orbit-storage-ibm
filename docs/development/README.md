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

## Change expectations

Keep S3-compatible upload, read, pagination, and error behavior in `orbit-storage-s3`. Test IBM
configuration and HMAC injection locally with fakes. If a change requires different provider
semantics, document the contract gap and update the ADR before adding a second implementation.
Include package build and artifact inspection in release changes.
