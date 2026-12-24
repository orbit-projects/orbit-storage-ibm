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
"""Deterministic checks for IBM configuration and shared S3 composition."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any

import pytest
from orbit_storage import StorageConfigurationError
from pydantic import SecretStr

from orbit_storage_ibm import IBMObjectStore, IBMStorageConfig

ENDPOINT = "https://s3.us-south.cloud-object-storage.appdomain.cloud"


class FakeBody:
    """One-chunk fake response body with explicit asynchronous cleanup."""

    def __init__(
        self, *, gate: asyncio.Event | None = None, started: asyncio.Event | None = None
    ) -> None:
        self.chunks = [b"payload", b""]
        self.gate = gate
        self.started = started
        self.closed = False

    async def __aenter__(self) -> FakeBody:
        """Return the managed body stream."""
        return self

    async def __aexit__(self, *_: object) -> None:
        """Record response cleanup."""
        self.closed = True

    async def read(self, amount: int = -1) -> bytes:
        """Return the next fake response chunk."""
        if self.started is not None:
            self.started.set()
        if self.gate is not None:
            await self.gate.wait()
        return self.chunks.pop(0)


class FakeClient:
    """Provide the S3 calls needed by the IBM facade tests."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.body = FakeBody()

    async def put_object(self, **kwargs: Any) -> dict[str, Any]:
        """Record one byte upload."""
        self.calls.append(("put_object", kwargs))
        return {"ETag": '"etag"'}

    async def get_object(self, **kwargs: Any) -> dict[str, Any]:
        """Return one streaming download response."""
        self.calls.append(("get_object", kwargs))
        return {
            "Body": self.body,
            "ContentLength": 7,
            "ContentType": "text/plain",
            "ETag": '"etag"',
        }

    async def head_object(self, **kwargs: Any) -> dict[str, Any]:
        """Report that the fake object exists."""
        self.calls.append(("head_object", kwargs))
        return {}

    async def delete_object(self, **kwargs: Any) -> dict[str, Any]:
        """Record a delete after the store's existence check."""
        self.calls.append(("delete_object", kwargs))
        return {}

    async def list_objects_v2(self, **kwargs: Any) -> dict[str, Any]:
        """Return an empty complete object page."""
        self.calls.append(("list_objects_v2", kwargs))
        return {"Contents": [], "IsTruncated": False}


class FakeClientContext:
    """Async context for one fake aiobotocore client."""

    def __init__(self, client: FakeClient) -> None:
        self.client = client
        self.closed = False

    async def __aenter__(self) -> FakeClient:
        """Return the fake S3 client."""
        return self.client

    async def __aexit__(self, *_: object) -> None:
        """Record SDK client shutdown."""
        self.closed = True


class FakeSession:
    """Capture SDK endpoint and HMAC arguments without opening a network connection."""

    def __init__(self, client: FakeClient) -> None:
        self.client = client
        self.context = FakeClientContext(client)
        self.service_name: str | None = None
        self.options: dict[str, Any] = {}

    def create_client(self, service_name: str, **kwargs: Any) -> FakeClientContext:
        """Record one client creation request and return its fake context."""
        self.service_name = service_name
        self.options = kwargs
        return self.context


def make_config() -> IBMStorageConfig:
    """Create safe synthetic IBM COS settings for one test."""
    return IBMStorageConfig(
        bucket="orbit-test-bucket",
        endpoint_url=ENDPOINT,
        signing_region="us-south",
        access_key_id=SecretStr("access-test"),
        secret_access_key=SecretStr("secret-test"),
    )


@pytest.mark.asyncio
async def test_hmac_credentials_endpoint_and_store_calls_are_delegated() -> None:
    client = FakeClient()
    session = FakeSession(client)
    store = IBMObjectStore(make_config(), session_factory=lambda: session)

    uploaded = await store.put("report.txt", b"payload", content_type="text/plain")
    downloaded = await store.get("report.txt")
    assert downloaded is not None
    async with downloaded:
        chunks = [chunk async for chunk in downloaded.body]
    deleted = await store.delete("report.txt")
    page = await store.list_page("reports/", limit=23, continuation_token="opaque")
    await store.aclose()

    assert uploaded.size_bytes == 7
    assert chunks == [b"payload"]
    assert downloaded.info.key == "report.txt"
    assert deleted
    assert page.items == ()
    assert session.service_name == "s3"
    assert session.options["endpoint_url"] == ENDPOINT
    assert session.options["region_name"] == "us-south"
    assert session.options["aws_access_key_id"] == "access-test"
    assert session.options["aws_secret_access_key"] == "secret-test"
    assert session.context.closed
    assert client.body.closed
    assert [name for name, _ in client.calls] == [
        "put_object",
        "get_object",
        "head_object",
        "delete_object",
        "list_objects_v2",
    ]
    assert client.calls[-1][1]["MaxKeys"] == 23
    assert client.calls[-1][1]["ContinuationToken"] == "opaque"


@pytest.mark.asyncio
async def test_cancelled_download_closes_body_and_releases_store_resources() -> None:
    gate, started = asyncio.Event(), asyncio.Event()
    client = FakeClient()
    client.body = FakeBody(gate=gate, started=started)
    session = FakeSession(client)
    store = IBMObjectStore(make_config(), session_factory=lambda: session)

    downloaded = await store.get("report.txt")
    assert downloaded is not None
    read = asyncio.create_task(downloaded.body.__anext__())
    await asyncio.wait_for(started.wait(), timeout=1)
    read.cancel()
    with pytest.raises(asyncio.CancelledError):
        await read

    assert client.body.closed
    await store.aclose()
    assert session.context.closed


@pytest.mark.asyncio
async def test_environment_hmac_credentials_are_resolved_lazily(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("COS_HMAC_ACCESS_KEY_ID", "environment-access")
    monkeypatch.setenv("COS_HMAC_SECRET_ACCESS_KEY", "environment-secret")
    client = FakeClient()
    session = FakeSession(client)
    store = IBMObjectStore(
        IBMStorageConfig(
            bucket="orbit-test-bucket", endpoint_url=ENDPOINT, signing_region="us-south"
        ),
        session_factory=lambda: session,
    )

    assert session.service_name is None
    await store.put("ready", b"yes")
    await store.aclose()

    assert session.options["aws_access_key_id"] == "environment-access"
    assert session.options["aws_secret_access_key"] == "environment-secret"


@pytest.mark.asyncio
async def test_missing_hmac_credentials_fail_without_network(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("COS_HMAC_ACCESS_KEY_ID", raising=False)
    monkeypatch.delenv("COS_HMAC_SECRET_ACCESS_KEY", raising=False)
    created = False

    def make_session() -> FakeSession:
        nonlocal created
        created = True
        return FakeSession(FakeClient())

    store = IBMObjectStore(
        IBMStorageConfig(
            bucket="orbit-test-bucket", endpoint_url=ENDPOINT, signing_region="us-south"
        ),
        session_factory=make_session,
    )

    with pytest.raises(StorageConfigurationError):
        await store.put("ready", b"yes")

    assert not created
    await store.aclose()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"bucket": "bad_bucket"},
        {"bucket": "bad..bucket"},
        {"bucket": "cosv1-blocked"},
        {"endpoint_url": "http://s3.example"},
        {"endpoint_url": "https://user:password@s3.example"},
        {"endpoint_url": "https://s3.example/path"},
        {"endpoint_url": "https://s3.example:invalid"},
        {"endpoint_url": "https://s3.example\n.evil"},
        {"signing_region": "us-south\nInjected: yes"},
        {"part_size_bytes": 5 * 1024 * 1024, "max_concurrent_stream_uploads": 13},
        {"read_chunk_size": 16 * 1024 * 1024, "max_concurrent_downloads": 5},
    ],
)
def test_invalid_endpoint_bucket_and_memory_limits_are_rejected(kwargs: Mapping[str, Any]) -> None:
    values: dict[str, Any] = {
        "bucket": "orbit-test-bucket",
        "endpoint_url": ENDPOINT,
        "signing_region": "us-south",
    }
    values.update(kwargs)

    with pytest.raises(ValueError):
        IBMStorageConfig(**values)


def test_config_and_repr_do_not_disclose_hmac_values() -> None:
    config = make_config()

    assert "access-test" not in repr(config)
    assert "secret-test" not in repr(config)
