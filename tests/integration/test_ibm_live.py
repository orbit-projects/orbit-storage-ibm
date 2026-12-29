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
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the License for the
# specific language governing permissions and limitations under the License.
"""Opt-in integration coverage against a dedicated IBM Cloud Object Storage bucket."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest

from orbit_storage_ibm import IBMObjectStore, IBMStorageConfig


@pytest.mark.asyncio
async def test_live_bucket_stream_put_get_list_and_delete() -> None:
    """Exercise IBM HMAC signing and the delegated S3 path under a dedicated test prefix."""
    endpoint = os.environ.get("ORBIT_IBM_COS_TEST_ENDPOINT")
    region = os.environ.get("ORBIT_IBM_COS_TEST_REGION")
    bucket = os.environ.get("ORBIT_IBM_COS_TEST_BUCKET")
    prefix = os.environ.get("ORBIT_IBM_COS_TEST_PREFIX", "").strip("/")
    access_key = os.environ.get("COS_HMAC_ACCESS_KEY_ID")
    secret_key = os.environ.get("COS_HMAC_SECRET_ACCESS_KEY")
    if (
        not endpoint
        or not region
        or not bucket
        or not prefix
        or not access_key
        or not secret_key
    ):
        pytest.skip(
            "Set ORBIT_IBM_COS_TEST_ENDPOINT, ORBIT_IBM_COS_TEST_REGION, "
            "ORBIT_IBM_COS_TEST_BUCKET, ORBIT_IBM_COS_TEST_PREFIX, "
            "COS_HMAC_ACCESS_KEY_ID, and COS_HMAC_SECRET_ACCESS_KEY to enable "
            "live IBM COS coverage."
        )

    store = IBMObjectStore(
        IBMStorageConfig(bucket=bucket, endpoint_url=endpoint, signing_region=region)
    )
    run_id = uuid4().hex
    key = f"{prefix}/{run_id}"
    payload = f"orbit IBM COS integration {run_id}".encode()
    created = False

    async def upload_chunks() -> AsyncIterator[bytes]:
        midpoint = len(payload) // 2
        yield payload[:midpoint]
        yield payload[midpoint:]

    try:
        info = await store.put(
            key,
            upload_chunks(),
            content_type="application/octet-stream",
            metadata={"orbit-test-run": run_id},
        )
        created = True
        assert info.size_bytes == len(payload)

        downloaded = await store.get(key)
        assert downloaded is not None
        async with downloaded:
            assert downloaded.info.content_type == "application/octet-stream"
            assert downloaded.info.metadata["orbit-test-run"] == run_id
            received = b"".join([chunk async for chunk in downloaded.body])
        assert received == payload

        page = await store.list_page(prefix=key, limit=10)
        assert [item.key for item in page.items] == [key]
        assert page.continuation_token is None

        assert await store.delete(key)
        created = False
        assert await store.get(key) is None
        assert not await store.delete(key)
    finally:
        try:
            if created:
                await store.delete(key)
        finally:
            await store.aclose()
