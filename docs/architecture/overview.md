# Architecture

## Responsibility map

`orbit-storage` defines provider-neutral object, page, reader, error, and lifecycle contracts.
`orbit-storage-s3` implements those contracts with aiobotocore and S3-compatible operations.
`orbit-storage-ibm` supplies IBM COS endpoint, region, bucket, and HMAC credentials, then composes
the shared S3 implementation. The IBM package does not maintain a parallel multipart, pagination,
download-stream, or error-mapping implementation.

```text
Application
    └── orbit-storage.ObjectStore
          └── orbit-storage-ibm.IBMObjectStore
                ├── IBM endpoint + HMAC configuration
                └── orbit-storage-s3.S3ObjectStore
                      └── aiobotocore / IBM COS S3-compatible API
```

Core plugin registration, if used, belongs to the capability integration layer. This package does
not own application lifecycle orchestration.

## Configuration and credentials

IBM COS accepts HMAC access and secret keys for S3-compatible libraries. Keys are supplied using
Pydantic `SecretStr` or the `COS_HMAC_ACCESS_KEY_ID` and
`COS_HMAC_SECRET_ACCESS_KEY` environment variables. The pair is resolved lazily on first
operation and cached for the store lifetime. IBM API-key OAuth mode is not included: it requires
IBM-specific SDK signing behavior that the shared aiobotocore adapter does not provide.

The endpoint must be an HTTPS origin for the bucket's region. The signing region must match that
endpoint. The bucket is assumed to exist and be accessible to the HMAC service identity.

## Operations and lifecycle

`put`, `get`, `delete`, and `list_page` delegate directly to `S3ObjectStore`. The shared adapter
owns bounded multipart upload buffering, partial-upload abort, streamed downloads, pagination
tokens, normalized metadata, missing-object checks, and sanitized provider errors. `IBMObjectStore`
delegates shutdown through `aclose()` and its async context manager. The shared S3 adapter rejects
new operations, closes open download streams, and waits for admitted operations before closing the
SDK client. Callers must still close returned `StoredObject` streams during normal operation.

The adapter maps the shared bucket and key request parameters to IBM's S3-compatible API. It does
not create or delete buckets, configure IAM policies, or expose IBM-specific retention, version,
encryption-key, or replication APIs.

## Decision records

- [ADR 0001: Compose the shared S3 adapter and support HMAC credentials](adr/0001-compose-s3-adapter.md)

## IBM references

- [IBM Python client configuration and credential modes](https://cloud.ibm.com/docs/cloud-object-storage?topic=cloud-object-storage-python)
- [IBM HMAC credentials](https://cloud.ibm.com/docs/cloud-object-storage?topic=cloud-object-storage-uhc-hmac-credentials-main)
- [IBM COS S3 API compatibility reference](https://cloud.ibm.com/docs/apis/cos/cos-compatibility)
