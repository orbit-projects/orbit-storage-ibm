# Roadmap

This list records scope, not delivery or service-support promises.

## Alpha foundation

- [x] Provide IBM endpoint, signing region, bucket, and HMAC configuration.
- [x] Compose all five Orbit object-store operations through `orbit-storage-s3`.
- [x] Test credential injection, delegation, streaming cleanup, and configuration without a live account.
- [ ] Complete hosted Python 3.11–3.14 CI and package verification.
- [ ] Gather optional compatibility evidence against an isolated IBM COS bucket.

## Follow-up evaluation

- [ ] Evaluate IBM API-key OAuth authentication and its dependency boundary before adding it.
- [ ] Document deployment permissions and repository release settings after external configuration is verified.
- [ ] Review new IBM COS compatibility changes against the pinned aiobotocore range.

No live-service or production-support claim is made by this roadmap.
