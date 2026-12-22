# ADR 0001: Compose the shared S3 adapter and support HMAC credentials

- Status: Accepted for the alpha implementation
- Date: 2026-12-23

## Context

IBM Cloud Object Storage exposes a documented subset of the S3 API and HMAC key pairs for
S3-compatible libraries. `orbit-storage-s3` already implements the Orbit Storage contract,
including bounded multipart uploads, streamed response cleanup, pagination, and error mapping.
Copying those methods into an IBM package would create two implementations of the same protocol
and let their behavior drift. IBM's API-key OAuth authentication path uses IBM SDK-specific
signing behavior that is outside the shared aiobotocore adapter.

## Decision

`orbit-storage-ibm` composes `orbit-storage-s3.S3ObjectStore`. It owns IBM endpoint, bucket,
signing-region, and HMAC credential configuration and injects the keys into aiobotocore client
creation. The first alpha supports HMAC authentication only. It requires an existing bucket and
does not create buckets or manage IBM IAM policies.

## Consequences

- Multipart transfer, streaming, pagination, and normalized errors have one implementation.
- The IBM package depends on both `orbit-storage` and `orbit-storage-s3`; versions must remain
  contract compatible.
- Applications using this adapter also install the shared S3 adapter package.
- API-key OAuth requires a separately designed IBM-specific dependency and signing layer before it
  can be supported.
- Local fakes verify composition and request configuration but do not prove IBM account behavior.

## Validation required for future changes

Run the adapter's fake-backed matrix, S3 adapter checks, archive validation, and dependency audit.
Live checks, if introduced, must use a dedicated non-production bucket and be opt-in.
