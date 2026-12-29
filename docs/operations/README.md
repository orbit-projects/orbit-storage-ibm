# Operations

## Provisioning

Create an IBM COS instance and bucket separately. Create a service credential with HMAC enabled
and assign only the object actions needed by the application. IBM COS bucket names are globally
unique; the adapter intentionally does not provision or delete buckets. Choose the service
endpoint matching the bucket's region and set `signing_region` to the same region.

## Credentials

Inject the HMAC access and secret keys through `SecretStr` or `COS_HMAC_ACCESS_KEY_ID` and
`COS_HMAC_SECRET_ACCESS_KEY`. Avoid source files, command-line arguments, logs, and checked-in
environment files. The adapter reads environment values lazily and retains the resulting pair for
its store lifetime. Rotation therefore requires replacing the store instance after credentials
are rotated.

## Streaming and memory

The implementation inherits transfer settings from `orbit-storage-s3`. Its default streamed upload
part size is 8 MiB with four concurrent uploads; their product must fit within the adapter's 64 MiB
buffer allowance. Downloads default to 64 KiB chunks and sixteen concurrent responses, bounded by
the same allowance. A stream producer may be consumed once and cannot assume retries can replay it.
Callers must close each returned object with `async with` or `aclose()`.

Store shutdown delegates to `orbit-storage-s3`: it rejects new operations, closes open download
streams, and waits for admitted operations before closing the client. Provider retry behavior
follows aiobotocore's configured S3 adapter settings; this IBM facade does not add retries.

## Diagnostics

Errors are normalized by `orbit-storage-s3`; raw SDK messages and credentials are not part of its
public error text. Do not enable HTTP wire logging in a way that captures signed authorization
headers, object contents, or customer metadata. The default suite does not contact IBM COS. The opt-in live test and its required identity scope are
documented in the [development guide](../development/README.md).
