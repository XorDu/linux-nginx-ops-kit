import json
import os
from pathlib import Path

import pytest

from ops_audit.cli import main as cli_main
from ops_audit.db_probe import probe_mongodb

POSTGRES_DSN = os.environ.get("POSTGRES_DSN", "")
MONGODB_URI = os.environ.get("MONGODB_URI", "")


def test_cli_verify_nginx_passes(capsys):
    nginx_dir = Path(__file__).resolve().parent.parent / "nginx"
    code = cli_main(["verify-nginx", str(nginx_dir)])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is True


def test_cli_checksum_write_and_verify(tmp_path: Path, capsys):
    target = tmp_path / "data.dump"
    target.write_bytes(b"dump-content")
    assert cli_main(["checksum", str(target)]) == 0
    out1 = json.loads(capsys.readouterr().out)
    assert cli_main(["checksum", out1["manifest"], "--verify"]) == 0
    out2 = json.loads(capsys.readouterr().out)
    assert out2["ok"] is True


def test_probe_mongodb_unreachable_returns_structured_failure():
    res = probe_mongodb("mongodb://127.0.0.1:27999", timeout_ms=300)
    assert res.ok is False
    assert res.engine == "mongodb"
    assert res.error


def test_probe_postgres_unreachable_returns_structured_failure():
    pytest.importorskip("psycopg")
    from ops_audit.db_probe import probe_postgres

    res = probe_postgres("postgresql://127.0.0.1:59999/nonexistent", timeout_seconds=1)
    assert res.ok is False
    assert res.engine == "postgresql"
    assert res.error


@pytest.mark.skipif(not POSTGRES_DSN, reason="POSTGRES_DSN not configured")
def test_live_postgres_probe_roundtrip():
    from ops_audit.db_probe import probe_postgres

    res = probe_postgres(POSTGRES_DSN)
    assert res.ok is True, f"Postgres probe failed: {res.error}"
    assert res.roundtrip_verified is True
    assert "PostgreSQL" in res.version


@pytest.mark.skipif(not MONGODB_URI, reason="MONGODB_URI not configured")
def test_live_mongodb_probe_roundtrip():
    res = probe_mongodb(MONGODB_URI)
    assert res.ok is True, f"MongoDB probe failed: {res.error}"
    assert res.roundtrip_verified is True
    assert res.version
