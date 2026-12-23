import os
from pathlib import Path

import pytest

from ops_audit.checksum import (
    compute_sha256,
    plan_retention_prune,
    verify_manifest,
    write_manifest,
)


def test_write_and_verify_manifest_roundtrip(tmp_path: Path):
    artifact = tmp_path / "pg_backup.dump"
    artifact.write_bytes(b"PGDMP-test-payload-12345")
    manifest = write_manifest(artifact)

    assert manifest.is_file()
    ok, errors = verify_manifest(manifest)
    assert ok is True
    assert errors == []


def test_verify_manifest_detects_tampered_file(tmp_path: Path):
    artifact = tmp_path / "mongo.archive.gz"
    artifact.write_bytes(b"original-bytes")
    manifest = write_manifest(artifact)

    artifact.write_bytes(b"tampered-bytes")
    ok, errors = verify_manifest(manifest)
    assert ok is False
    assert len(errors) == 1
    assert "Checksum mismatch" in errors[0]


def test_verify_manifest_detects_missing_artifact(tmp_path: Path):
    artifact = tmp_path / "missing.dump"
    artifact.write_bytes(b"data")
    manifest = write_manifest(artifact)
    artifact.unlink()

    ok, errors = verify_manifest(manifest)
    assert ok is False
    assert "Missing artifact" in errors[0]


def test_compute_sha256_deterministic(tmp_path: Path):
    f = tmp_path / "sample.bin"
    f.write_bytes(b"hello-ops")
    assert compute_sha256(f) == compute_sha256(f)
    assert len(compute_sha256(f)) == 64


def test_plan_retention_prune_keeps_newest_and_prunes_oldest(tmp_path: Path):
    files = []
    for idx in range(5):
        p = tmp_path / f"pg_backup_0{idx}.dump"
        p.write_bytes(b"x")
        os.utime(p, (1000 + idx * 10, 1000 + idx * 10))
        files.append(p)

    plan = plan_retention_prune(tmp_path, pattern="*.dump", keep_latest=3)
    assert [p.name for p in plan.keep] == [
        "pg_backup_04.dump",
        "pg_backup_03.dump",
        "pg_backup_02.dump",
    ]
    assert [p.name for p in plan.prune] == [
        "pg_backup_01.dump",
        "pg_backup_00.dump",
    ]

    with pytest.raises(ValueError):
        plan_retention_prune(tmp_path, keep_latest=0)
