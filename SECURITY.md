# Security Policy

## Reporting a vulnerability

Do not report security vulnerabilities in public issues. Use the private
[GitHub Security Advisory](https://github.com/orbit-projects/orbit-storage-ibm/security/advisories/new)
reporting flow. Include affected versions, impact, and safe reproduction steps. Never attach HMAC
keys, object contents, customer data, or raw authenticated requests.

This adapter is an unpublished alpha and has no declared support window.

## Security boundaries

The adapter sends HMAC-signed requests to the configured HTTPS endpoint. Treat endpoint, signing
region, bucket, and credentials as trusted deployment configuration. Bucket policy, IAM actions,
network controls, encryption settings, and access to returned object bytes remain deployment and
IBM service responsibilities. Review [the security guide](docs/security/overview.md).
