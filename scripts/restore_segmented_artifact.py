"""Restore a pinned segmented artifact without publishing or extracting its bytes."""

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory


def require(condition, message):
    if not condition:
        raise ValueError(message)


def valid_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def validate_entry(entry):
    require(isinstance(entry, dict), "Invalid manifest entry")
    name = entry.get("name")
    require(
        isinstance(name, str)
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name) is not None,
        "Unsafe artifact filename",
    )
    size = entry.get("bytes")
    require(type(size) is int and size > 0, "Invalid artifact size")
    require(valid_digest(entry.get("sha256")), "Invalid artifact digest")


def restore(manifest, parts_dir, output, manifest_sha256, archive_sha256):
    """Verify trusted pins, stream exact parts, and atomically create output."""
    require(valid_digest(manifest_sha256), "Invalid manifest pin")
    require(valid_digest(archive_sha256), "Invalid archive pin")
    raw = manifest.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == manifest_sha256, "Manifest hash mismatch")
    data = json.loads(raw)
    require(isinstance(data, dict), "Invalid manifest")
    original = data.get("original")
    validate_entry(original)
    require(original["sha256"] == archive_sha256, "Archive pin mismatch")
    require(output.name == original["name"], "Output filename mismatch")
    parts = data.get("parts")
    require(isinstance(parts, list) and parts, "Missing parts")
    for index, part in enumerate(parts, 1):
        validate_entry(part)
        require(
            part["name"] == f'{original["name"]}.part{index:02d}',
            "Unexpected part name or order",
        )
    require(
        sum(p["bytes"] for p in parts) == original["bytes"], "Part size mismatch"
    )
    if output.exists() or output.is_symlink():
        raise FileExistsError("Output already exists; choose an empty destination")
    total = hashlib.sha256()
    with TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "verified-artifact"
        with staged.open("xb") as dst:
            staged.chmod(0o600)
            for part in parts:
                nominal = parts_dir / part["name"]
                # Some binary-download clients append .bin to nonstandard suffixes.
                candidates = [nominal, nominal.with_name(nominal.name + ".bin")]
                found = [p for p in candidates if p.exists() or p.is_symlink()]
                require(
                    len(found) == 1, f'Missing or ambiguous part: {part["name"]}'
                )
                source = found[0]
                require(source.is_file() and not source.is_symlink(), "Unsafe part type")
                digest = hashlib.sha256()
                remaining = part["bytes"]
                with source.open("rb") as src:
                    while remaining:
                        chunk = src.read(min(remaining, 1024 * 1024))
                        require(bool(chunk), f'Short part: {part["name"]}')
                        remaining -= len(chunk)
                        digest.update(chunk)
                        total.update(chunk)
                        dst.write(chunk)
                    require(not src.read(1), f'Oversize part: {part["name"]}')
                require(
                    digest.hexdigest() == part["sha256"],
                    f'Part hash mismatch: {part["name"]}',
                )
            dst.flush()
            os.fsync(dst.fileno())
        require(staged.stat().st_size == original["bytes"], "Archive size mismatch")
        require(total.hexdigest() == archive_sha256, "Archive hash mismatch")
        # Same-filesystem link refuses replacement, even if a concurrent writer won.
        os.link(staged, output)
    return {"bytes": original["bytes"], "parts": len(parts), "sha256": archive_sha256}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--parts-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--archive-sha256", required=True)
    args = parser.parse_args()
    try:
        receipt = restore(
            args.manifest,
            args.parts_dir,
            args.output,
            args.manifest_sha256,
            args.archive_sha256,
        )
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Artifact restoration failed: {exc}\n")
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    main()
