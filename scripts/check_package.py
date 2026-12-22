#!/usr/bin/env python3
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
"""Inspect IBM adapter wheel and sdist content before release."""

from __future__ import annotations

import sys
import tarfile
import zipfile
from email.parser import Parser
from pathlib import Path

REQUIRED_MODULE_FILES = {"orbit_storage_ibm/__init__.py", "orbit_storage_ibm/py.typed"}
FORBIDDEN_PARTS = {".git", ".venv", "__pycache__", "tests", "dist"}


def check_names(archive_name: str, names: set[str]) -> None:
    """Reject local environments, tests, and bytecode from release archives."""
    for name in names:
        parts = set(name.split("/"))
        if parts.intersection(FORBIDDEN_PARTS):
            raise ValueError(f"unexpected local content in {archive_name}: {name}")
        if name.endswith((".pyc", ".pyo")):
            raise ValueError(f"bytecode in {archive_name}: {name}")


def verify_metadata(text: str, archive_name: str) -> None:
    """Require stable distribution identity and Apache licensing."""
    metadata = Parser().parsestr(text)
    if metadata["Name"] != "orbit-storage-ibm":
        raise ValueError(f"unexpected distribution name in {archive_name}")
    if metadata["License-Expression"] != "Apache-2.0":
        raise ValueError(f"unexpected license in {archive_name}")


def check_wheel(path: Path) -> None:
    """Require the typed public package and wheel metadata."""
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        if not names >= REQUIRED_MODULE_FILES:
            raise ValueError(f"{path.name} is missing required package files")
        metadata_files = [name for name in names if name.endswith(".dist-info/METADATA")]
        if len(metadata_files) != 1:
            raise ValueError(f"{path.name} must contain one METADATA file")
        verify_metadata(archive.read(metadata_files[0]).decode("utf-8"), path.name)
        check_names(path.name, names)


def check_sdist(path: Path) -> None:
    """Require source, license, and PEP 639 metadata in a source archive."""
    with tarfile.open(path, "r:gz") as archive:
        names = {member.name for member in archive.getmembers() if member.isfile()}
        relative = {"/".join(name.split("/", 1)[1:]) for name in names if "/" in name}
        if "LICENSE" not in relative or "src/orbit_storage_ibm/__init__.py" not in relative:
            raise ValueError(f"{path.name} is missing its license or package source")
        metadata_files = [name for name in names if name.endswith("/PKG-INFO")]
        if len(metadata_files) != 1:
            raise ValueError(f"{path.name} must contain one PKG-INFO file")
        stream = archive.extractfile(metadata_files[0])
        if stream is None:
            raise ValueError(f"{path.name} PKG-INFO is unreadable")
        verify_metadata(stream.read().decode("utf-8"), path.name)
        check_names(path.name, relative)


def main() -> int:
    """Check the single wheel and source archive in the requested dist directory."""
    if len(sys.argv) != 2:
        print("usage: check_package.py DIST_DIRECTORY", file=sys.stderr)
        return 2
    directory = Path(sys.argv[1])
    wheels = sorted(directory.glob("*.whl"))
    sdists = sorted(directory.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        raise SystemExit("expected exactly one wheel and one .tar.gz source archive")
    check_wheel(wheels[0])
    check_sdist(sdists[0])
    print(f"Validated {wheels[0].name} and {sdists[0].name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
