# Copyright 2026-present Orbit Contributors.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Pydantic configuration for IBM Cloud Object Storage access."""

from __future__ import annotations

import math
import re
from urllib.parse import urlsplit

from orbit_storage import StorageConfigurationError
from pydantic import BaseModel, ConfigDict, Field, SecretStr, StrictInt, StrictStr, model_validator

_BUCKET_NAME = re.compile(r"(?=.{3,63}\Z)[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\Z")


class IBMStorageConfig(BaseModel):
    """Trusted IBM COS endpoint, bucket, HMAC credentials, and bounded I/O settings.

    Access keys are read at the first provider request from ``COS_HMAC_ACCESS_KEY_ID`` and
    ``COS_HMAC_SECRET_ACCESS_KEY`` when either configured HMAC field is omitted. IBM API-key OAuth
    credentials are not accepted by this HMAC-only adapter. The pre-existing bucket is selected by
    ``bucket``; bucket creation and deletion are outside the Orbit object-store contract.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    bucket: StrictStr
    endpoint_url: StrictStr
    signing_region: StrictStr
    access_key_id: SecretStr | None = Field(default=None, repr=False)
    secret_access_key: SecretStr | None = Field(default=None, repr=False)
    part_size_bytes: StrictInt = Field(
        default=8 * 1024 * 1024, ge=5 * 1024 * 1024, le=64 * 1024 * 1024
    )
    max_concurrent_stream_uploads: StrictInt = Field(default=4, ge=1, le=12)
    read_chunk_size: StrictInt = Field(default=64 * 1024, ge=1, le=16 * 1024 * 1024)
    max_concurrent_downloads: StrictInt = Field(default=16, ge=1, le=256)
    connect_timeout_seconds: float = Field(default=5.0, gt=0, le=300)
    read_timeout_seconds: float = Field(default=30.0, gt=0, le=300)

    @model_validator(mode="after")
    def validate_configuration(self) -> IBMStorageConfig:
        """Reject malformed bucket, endpoint, and unbounded stream-buffer settings."""
        if (
            _BUCKET_NAME.fullmatch(self.bucket) is None
            or ".." in self.bucket
            or self.bucket.startswith(("cosv1-", "account-"))
            or re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", self.bucket) is not None
        ):
            raise StorageConfigurationError("IBM COS bucket must be a valid DNS-safe bucket name.")
        if (
            not self.signing_region
            or len(self.signing_region) > 128
            or self.signing_region.strip() != self.signing_region
            or any(
                ord(character) < 32 or ord(character) == 127 for character in self.signing_region
            )
        ):
            raise StorageConfigurationError(
                "IBM COS signing_region must be bounded non-empty text."
            )
        try:
            parsed = urlsplit(self.endpoint_url)
            valid_endpoint = (
                self.endpoint_url == self.endpoint_url.strip()
                and not any(
                    ord(character) < 32 or ord(character) == 127 for character in self.endpoint_url
                )
                and parsed.scheme == "https"
                and bool(parsed.hostname)
                and parsed.username is None
                and parsed.password is None
                and parsed.path in {"", "/"}
                and not parsed.query
                and not parsed.fragment
                and (parsed.port is None or 1 <= parsed.port <= 65535)
            )
        except ValueError:
            valid_endpoint = False
        if not valid_endpoint:
            raise StorageConfigurationError("IBM COS endpoint_url must be an HTTPS origin.")
        for name, value in (
            ("connect_timeout_seconds", self.connect_timeout_seconds),
            ("read_timeout_seconds", self.read_timeout_seconds),
        ):
            try:
                is_finite = math.isfinite(value)
            except OverflowError:
                is_finite = False
            if not is_finite:
                raise StorageConfigurationError(f"IBM COS {name} must be finite and positive.")
        if self.part_size_bytes * self.max_concurrent_stream_uploads > 64 * 1024 * 1024:
            raise StorageConfigurationError(
                "IBM COS concurrent upload buffering cannot exceed 64 MiB."
            )
        if self.read_chunk_size * self.max_concurrent_downloads > 64 * 1024 * 1024:
            raise StorageConfigurationError(
                "IBM COS concurrent read buffering cannot exceed 64 MiB."
            )
        return self


__all__ = ["IBMStorageConfig"]
