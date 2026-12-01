"""Offline installed-source gate. Run before importing the installed package."""

import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

PIN = "564279560bc29e7b2ef9a90272ddc44214461bd3"
UPSTREAM_ENV = "MIMESIS_SOURCE"


def verify() -> dict:
    checkout = os.environ.get(UPSTREAM_ENV)
    if not checkout:
        raise ValueError(f"Set {UPSTREAM_ENV} to a clean Mimesis checkout at {PIN}.")
    upstream = Path(checkout).resolve(strict=True)
    revision = subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(upstream), "rev-parse", "HEAD"], text=True
    ).strip()
    assert revision == PIN, revision
    assert not subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(upstream), "status", "--porcelain"], text=True
    ).strip(), "upstream must remain clean"
    dist = importlib.metadata.distribution("mimesis")
    assert dist.version == "21.0.0", dist.version
    license_id = dist.metadata.get("License-Expression") or dist.metadata.get("License")
    assert license_id == "MIT", license_id
    assert not [r for r in dist.requires or [] if "extra ==" not in r], dist.requires
    support = importlib.metadata.distribution("typing_extensions")
    assert support.version == "4.15.0", support.version
    assert support.metadata["License-Expression"] == "PSF-2.0"
    assert not support.requires, support.requires
    assert Path(support.locate_file("typing_extensions.py")).resolve().is_relative_to(Path(sys.prefix).resolve())
    installed = Path(dist.locate_file("mimesis")).resolve()
    assert installed.is_relative_to(Path(sys.prefix).resolve()), installed
    archive = subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(upstream), "archive", PIN, "mimesis"]
    )
    checked = 0
    normalized_json = 0
    digest = hashlib.sha256()
    with tarfile.open(fileobj=io.BytesIO(archive)) as source:
        for member in source:
            name = member.name
            if not member.isfile() or name.startswith("mimesis/datasets/locale_template/"):
                continue  # Excluded by the pinned wheel build configuration.
            expected = source.extractfile(member).read()
            actual = Path(dist.locate_file(name)).read_bytes()
            if name.endswith(".json"):
                # The pinned release workflow minifies datasets before building.
                assert json.loads(actual) == json.loads(expected), name
                normalized_json += 1
            else:
                assert actual.replace(b"\r\n", b"\n") == expected.replace(b"\r\n", b"\n"), f"installed source differs: {name}"
            digest.update(name.encode() + b"\0" + actual)
            checked += 1
    return {"sha": revision, "version": dist.version, "license": "MIT",
            "files_verified": checked,
            "json_logically_equal": normalized_json,
            "typing_extensions": "4.15.0 (PSF-2.0; no dependencies)",
            "source_digest": digest.hexdigest()}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
