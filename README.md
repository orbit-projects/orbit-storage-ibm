# Orbit Storage IBM

`orbit-storage-ibm` connects the `orbit-storage.ObjectStore` contract to an existing IBM Cloud
Object Storage bucket using the IBM S3-compatible endpoint and HMAC credentials. It composes
[`orbit-storage-s3`](https://github.com/orbit-projects/orbit-storage-s3), which owns object
operations, multipart upload, streamed reads, pagination, and normalized errors. This adapter owns
IBM endpoint, signing region, bucket, and credential configuration.

The contract distribution is `orbit-projects-storage`, built from the `orbit-storage` repository;
its Python imports remain under `orbit_storage`.

**Status:** unpublished alpha. The default suite uses deterministic fake clients. An opt-in
integration test exercises a configured IBM COS bucket with real HMAC credentials; see the
[development guide](docs/development/README.md). No live account or release-readiness claim is
made unless that test is run against the intended service.
The adapter supports Python 3.11 through 3.14; review the [changelog](CHANGELOG.md) when upgrading.

## Install and configure

```bash
# Run from the Orbit workspace root after checking out these sibling repositories.
python -m pip install -e ./orbit-storage -e ./orbit-storage-s3 -e ./orbit-storage-ibm
```

Create an IBM COS service credential with HMAC enabled and grant its service ID only the required
bucket and object actions. Provide the access and secret key with Pydantic `SecretStr`, or inject
`COS_HMAC_ACCESS_KEY_ID` and `COS_HMAC_SECRET_ACCESS_KEY` into the runtime environment.

```python
from pydantic import SecretStr
from orbit_storage_ibm import IBMObjectStore, IBMStorageConfig

store = IBMObjectStore(
    IBMStorageConfig(
        bucket="reports-prod-123",
        endpoint_url="https://s3.us-south.cloud-object-storage.appdomain.cloud",
        signing_region="us-south",
        access_key_id=SecretStr("injected-hmac-access-key"),
        secret_access_key=SecretStr("injected-hmac-secret-key"),
    )
)
try:
    await store.put("daily/report.txt", b"ready", content_type="text/plain")
    stored = await store.get("daily/report.txt")
    if stored is not None:
        async with stored:
            async for chunk in stored.body:
                consume(chunk)
finally:
    await store.aclose()
```

Use the service's HTTPS endpoint for the bucket's region and match `signing_region` to the endpoint.
The bucket must already exist. This adapter supports HMAC credentials for S3-compatible signing;
IBM API-key OAuth mode, bucket management, IAM policy creation, object versioning, and retention
operations are not exposed by `orbit-storage.ObjectStore`.

## Behavior and boundaries

All five `ObjectStore` operations delegate to `orbit-storage-s3`. The IBM adapter does not fork
its transfer or response-handling implementation. Stream uploads use the delegated adapter's
bounded multipart buffering and incomplete-upload abort behavior. Downloads are streamed and must
be closed by the caller using `async with`. Shutdown delegates to the S3 adapter, which rejects new
operations, closes open download streams, and waits for admitted operations before closing its
shared SDK client.

Consult [architecture](docs/architecture/overview.md), [operations](docs/operations/README.md),
[security](docs/security/overview.md), and [development](docs/development/README.md) before
deploying or contributing.

IBM's [Python COS client guide](https://cloud.ibm.com/docs/cloud-object-storage?topic=cloud-object-storage-python)
describes endpoint configuration and HMAC credentials. See the IBM
[HMAC credential guide](https://cloud.ibm.com/docs/cloud-object-storage?topic=cloud-object-storage-uhc-hmac-credentials-main)
and [S3 compatibility reference](https://cloud.ibm.com/docs/apis/cos/cos-compatibility) for
service-side requirements and operation support.

## Development checks

```bash
python -m pip install -e ../orbit-storage -e ../orbit-storage-s3 -e '.[dev]'
pytest --cov=orbit_storage_ibm --cov-report=term-missing
ruff check src tests scripts
ruff format --check src tests scripts
mypy
python -m build
python scripts/check_package.py dist
pip-audit --skip-editable
```

The default tests use fake sessions and require no IBM credentials. The opt-in live test exercises
HMAC signing and delegated object operations against one configured bucket; it does not prove
compatibility with other regions, account policies, network configurations, or service conditions.
Licensed under Apache-2.0; see [LICENSE](LICENSE).
