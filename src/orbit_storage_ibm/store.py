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
"""IBM Cloud Object Storage implementation composed from Orbit's S3 adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterable, Callable, Mapping
from typing import Any, Protocol

from aiobotocore.session import get_session  # type: ignore[import-untyped]
from orbit_storage import (
    ObjectInfo,
    ObjectPage,
    ObjectStore,
    StorageConfigurationError,
    StoredObject,
)
from orbit_storage_s3 import S3Config, S3ObjectStore

from orbit_storage_ibm.config import IBMStorageConfig


class _Session(Protocol):
    """Small subset of an aiobotocore session used to inject IBM HMAC credentials."""

    def create_client(self, service_name: str, **kwargs: Any) -> Any:
        """Create a client using the provided endpoint and signing credentials."""


class _HMACSession:
    """Add scoped static HMAC keys to one private aiobotocore session."""

    def __init__(self, session: _Session, access_key_id: str, secret_access_key: str) -> None:
        """Bind secret credentials without exposing them in the session representation."""
        self._session = session
        self._access_key_id = access_key_id
        self._secret_access_key = secret_access_key

    def __repr__(self) -> str:
        """Keep HMAC key material out of diagnostics and interactive representations."""
        return "_HMACSession(credentials=[redacted])"

    def create_client(self, service_name: str, **kwargs: Any) -> Any:
        """Create the requested client with the configured HMAC key pair."""
        kwargs["aws_access_key_id"] = self._access_key_id
        kwargs["aws_secret_access_key"] = self._secret_access_key
        return self._session.create_client(service_name, **kwargs)


class IBMObjectStore(ObjectStore):
    """IBM COS adapter with IBM endpoint and HMAC settings over shared S3 behavior.

    This class owns IBM configuration and credential injection. The `orbit-storage-s3` adapter
    owns multipart uploads, bounded download streams, pagination, metadata normalization, and
    provider error handling, avoiding a second implementation of S3-compatible object semantics.
    """

    def __init__(
        self,
        config: IBMStorageConfig,
        *,
        session_factory: Callable[[], _Session] | None = None,
    ) -> None:
        """Create the store without reading ambient credentials or opening network resources.

        Args:
            config: Validated IBM COS bucket, endpoint, signing region, and stream limits.
            session_factory: Optional aiobotocore session factory for deterministic tests.
        """
        if not isinstance(config, IBMStorageConfig):
            raise TypeError("config must be an IBMStorageConfig instance.")
        self.config = config
        self._session_factory = session_factory or get_session
        self._credentials: tuple[str, str] | None = None
        self._store = S3ObjectStore(
            S3Config(
                bucket=config.bucket,
                region_name=config.signing_region,
                endpoint_url=config.endpoint_url,
                part_size_bytes=config.part_size_bytes,
                max_concurrent_stream_uploads=config.max_concurrent_stream_uploads,
                read_chunk_size=config.read_chunk_size,
                max_concurrent_downloads=config.max_concurrent_downloads,
                connect_timeout_seconds=config.connect_timeout_seconds,
                read_timeout_seconds=config.read_timeout_seconds,
            ),
            session_factory=self._new_session,
        )

    def _new_session(self) -> _HMACSession:
        """Resolve configured or environment HMAC credentials only when the SDK client opens."""
        access_key, secret_key = self._credentials_or_error()
        return _HMACSession(self._session_factory(), access_key, secret_key)

    def _credentials_or_error(self) -> tuple[str, str]:
        """Read and cache a complete HMAC pair without exposing it in diagnostics."""
        if self._credentials is not None:
            return self._credentials
        access_key = (
            self.config.access_key_id.get_secret_value()
            if self.config.access_key_id is not None
            else os.environ.get("COS_HMAC_ACCESS_KEY_ID")
        )
        secret_key = (
            self.config.secret_access_key.get_secret_value()
            if self.config.secret_access_key is not None
            else os.environ.get("COS_HMAC_SECRET_ACCESS_KEY")
        )
        if not access_key or not access_key.strip() or not secret_key or not secret_key.strip():
            raise StorageConfigurationError("IBM COS HMAC credentials are required.")
        self._credentials = (access_key, secret_key)
        return self._credentials

    async def put(
        self,
        key: str,
        body: bytes | AsyncIterable[bytes],
        *,
        content_type: str | None = None,
        metadata: Mapping[str, str] | None = None,
    ) -> ObjectInfo:
        """Create or replace one IBM COS object through the shared S3 implementation."""
        self._credentials_or_error()
        return await self._store.put(key, body, content_type=content_type, metadata=metadata)

    async def get(self, key: str) -> StoredObject | None:
        """Open one bounded streamed IBM COS download, or return `None` if absent."""
        self._credentials_or_error()
        return await self._store.get(key)

    async def delete(self, key: str) -> bool:
        """Delete one IBM COS object and report whether the preceding check found it."""
        self._credentials_or_error()
        return await self._store.delete(key)

    async def list_page(
        self,
        prefix: str = "",
        *,
        limit: int = 100,
        continuation_token: str | None = None,
    ) -> ObjectPage:
        """List one IBM COS page with an opaque bucket-scoped continuation token."""
        self._credentials_or_error()
        return await self._store.list_page(
            prefix, limit=limit, continuation_token=continuation_token
        )

    async def aclose(self) -> None:
        """Close the underlying aiobotocore client and release its connection pool."""
        await self._store.aclose()

    async def __aenter__(self) -> IBMObjectStore:
        """Return this store for `async with` lifecycle management."""
        return self

    async def __aexit__(self, *_: object) -> None:
        """Close the underlying client when leaving the async context."""
        await self.aclose()


__all__ = ["IBMObjectStore"]
