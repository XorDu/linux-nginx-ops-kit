import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_ufw_baseline_dry_run():
    proc = subprocess.run(
        ["bash", str(ROOT / "security" / "ufw-baseline.sh"), "--dry-run"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "[DRY-RUN] ufw default deny incoming" in proc.stdout
    assert "[DRY-RUN] ufw allow 443/tcp" in proc.stdout


def test_backup_postgres_dry_run():
    proc = subprocess.run(
        ["bash", str(ROOT / "scripts" / "backup_postgres.sh"), "--dry-run"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "[DRY-RUN] pg_dump --format=custom" in proc.stdout
    assert "sha256sum -c" in proc.stdout


def test_backup_mongodb_dry_run():
    proc = subprocess.run(
        ["bash", str(ROOT / "scripts" / "backup_mongodb.sh"), "--dry-run"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "[DRY-RUN] mongodump" in proc.stdout
    assert "sha256sum -c" in proc.stdout


def test_net_diag_json_output():
    proc = subprocess.run(
        ["bash", str(ROOT / "scripts" / "net_diag.sh"), "localhost", "80", "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(proc.stdout.strip())
    assert data["host"] == "localhost"
    assert data["port"] == 80
    assert isinstance(data["dns_ok"], bool)


def test_systemd_unit_contains_hardening_directives():
    unit = (ROOT / "systemd" / "webapp-hardened.service").read_text(encoding="utf-8")
    for directive in (
        "NoNewPrivileges=yes",
        "ProtectSystem=strict",
        "ProtectHome=yes",
        "PrivateTmp=yes",
        "MemoryMax=512M",
    ):
        assert directive in unit
