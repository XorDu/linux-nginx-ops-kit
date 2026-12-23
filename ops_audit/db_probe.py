"""Live connectivity and round-trip probes for PostgreSQL and MongoDB."""

from __future__ import annotations

import time
import uuid
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ProbeResult:
    ok: bool
    engine: str
    latency_ms: float
    version: str
    roundtrip_verified: bool
    error: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def probe_postgres(dsn: str, timeout_seconds: int = 5) -> ProbeResult:
    """Connect to PostgreSQL, measure latency, read version, and verify temp-table round-trip."""
    import psycopg

    t0 = time.perf_counter()
    try:
        with psycopg.connect(dsn, connect_timeout=timeout_seconds) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT version()")
                version_row = cur.fetchone()
                version_str = str(version_row[0]) if version_row else "unknown"

                marker = str(uuid.uuid4())
                cur.execute(
                    "CREATE TEMP TABLE ops_probe_tmp (id TEXT PRIMARY KEY) ON COMMIT DROP"
                )
                cur.execute("INSERT INTO ops_probe_tmp (id) VALUES (%s)", (marker,))
                cur.execute("SELECT id FROM ops_probe_tmp WHERE id = %s", (marker,))
                fetched = cur.fetchone()
                roundtrip_ok = fetched is not None and fetched[0] == marker
            conn.commit()
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return ProbeResult(
            ok=roundtrip_ok,
            engine="postgresql",
            latency_ms=latency_ms,
            version=version_str,
            roundtrip_verified=roundtrip_ok,
        )
    except Exception as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return ProbeResult(
            ok=False,
            engine="postgresql",
            latency_ms=latency_ms,
            version="",
            roundtrip_verified=False,
            error=str(exc),
        )


def probe_mongodb(
    uri: str,
    db_name: str = "ops_audit_probe",
    timeout_ms: int = 5000,
) -> ProbeResult:
    """Connect to MongoDB, run ping + buildInfo, and verify insert/find/delete round-trip."""
    from pymongo import MongoClient

    t0 = time.perf_counter()
    client = MongoClient(uri, serverSelectionTimeoutMS=timeout_ms)
    try:
        admin_db = client.admin
        admin_db.command("ping")
        build_info = admin_db.command("buildInfo")
        version_str = str(build_info.get("version", "unknown"))

        db = client[db_name]
        db.command("dbStats")
        coll = db["ops_probe_checks"]
        marker = str(uuid.uuid4())
        coll.insert_one({"_id": marker, "source": "ops_audit"})
        doc = coll.find_one({"_id": marker})
        coll.delete_one({"_id": marker})
        roundtrip_ok = doc is not None and doc.get("_id") == marker

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return ProbeResult(
            ok=roundtrip_ok,
            engine="mongodb",
            latency_ms=latency_ms,
            version=version_str,
            roundtrip_verified=roundtrip_ok,
        )
    except Exception as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return ProbeResult(
            ok=False,
            engine="mongodb",
            latency_ms=latency_ms,
            version="",
            roundtrip_verified=False,
            error=str(exc),
        )
    finally:
        client.close()
