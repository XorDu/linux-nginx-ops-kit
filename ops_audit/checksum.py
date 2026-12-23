"""SHA-256 checksum manifest generation/verification and deterministic backup retention."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RetentionPlan:
    keep: list[Path]
    prune: list[Path]


def compute_sha256(file_path: Path, chunk_size: int = 65536) -> str:
    """Compute SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_manifest(target_file: Path, manifest_path: Path | None = None) -> Path:
    """Write a standard `<sha256>  <filename>` manifest file."""
    if not target_file.is_file():
        raise FileNotFoundError(f"Target file does not exist: {target_file}")
    dest = manifest_path or target_file.with_suffix(target_file.suffix + ".sha256")
    hex_digest = compute_sha256(target_file)
    dest.write_text(f"{hex_digest}  {target_file.name}\n", encoding="utf-8")
    return dest


def verify_manifest(manifest_path: Path, base_dir: Path | None = None) -> tuple[bool, list[str]]:
    """
    Verify all `<sha256>  <filename>` entries in a manifest file.

    Returns (all_ok, list_of_errors).
    """
    if not manifest_path.is_file():
        return False, [f"Manifest not found: {manifest_path}"]

    root = base_dir or manifest_path.parent
    errors: list[str] = []
    lines = [
        line.strip()
        for line in manifest_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not lines:
        return False, ["Manifest is empty."]

    for line in lines:
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            errors.append(f"Malformed manifest line: {line}")
            continue
        expected_hash, filename = parts[0].lower(), parts[1].strip()
        candidate = root / filename
        if not candidate.is_file():
            errors.append(f"Missing artifact: {filename}")
            continue
        actual_hash = compute_sha256(candidate)
        if actual_hash != expected_hash:
            errors.append(
                f"Checksum mismatch for {filename}: expected {expected_hash}, got {actual_hash}"
            )

    return len(errors) == 0, errors


def plan_retention_prune(
    backup_dir: Path,
    pattern: str = "*.dump",
    keep_latest: int = 7,
) -> RetentionPlan:
    """
    Deterministically select backup files to keep vs prune by mtime (newest first),
    with filename tie-breaking.
    """
    if keep_latest < 1:
        raise ValueError("keep_latest must be at least 1.")
    if not backup_dir.is_dir():
        return RetentionPlan(keep=[], prune=[])

    files = [p for p in backup_dir.glob(pattern) if p.is_file()]
    files.sort(key=lambda p: (p.stat().st_mtime, p.name), reverse=True)
    return RetentionPlan(
        keep=files[:keep_latest],
        prune=files[keep_latest:],
    )
