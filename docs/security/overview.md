# Security

## Assets and trust boundaries

Protected assets include IBM COS HMAC keys, signed request authorization, object contents, and
user metadata. The adapter sends signed requests only to the configured HTTPS endpoint. The
deployment must trust its TLS chain, endpoint, DNS resolution, and network route. An endpoint
change directs authenticated requests to a different host and must be reviewed as a security
configuration change.

## Credentials and permissions

Provide the HMAC pair with `SecretStr` or workload-injected environment variables. Grant the
associated IBM service ID only the necessary bucket and object actions. HMAC keys are long-lived
credentials; rotate them under the account policy and replace the store to pick up new values.
The adapter does not accept IBM API-key OAuth credentials in this alpha.

## Object data

The adapter does not log or include object bytes in errors. The shared S3 implementation streams
download chunks and bounds its requested buffering; applications must close early-terminated
streams. Object keys and metadata are validated by the provider-neutral Orbit Storage contract.
Applications remain responsible for authorization, tenant isolation, content scanning, retention,
and handling any bytes returned by `StoredObject`.

## Residual limits

This adapter cannot enforce IBM IAM roles, bucket policies, encryption configuration, data
residency, endpoint routing, or safe application use of downloaded bytes. Unit tests do not
validate these service-side settings. Use deployment policy and optional isolated-account checks.
