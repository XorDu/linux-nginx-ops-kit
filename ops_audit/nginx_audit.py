"""Static security policy auditor for Nginx configuration trees."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

REQUIRED_HEADERS = (
    "X-Content-Type-Options",
    "X-Frame-Options",
    "Referrer-Policy",
    "Strict-Transport-Security",
)

FORBIDDEN_PROTOCOLS = ("SSLv2", "SSLv3", "TLSv1 ", "TLSv1;", "TLSv1.1")


@dataclass(frozen=True)
class AuditReport:
    passed: bool
    checked_files: int
    findings: list[str]


def audit_nginx_directory(nginx_dir: Path) -> AuditReport:
    """Audit all `.conf` files under `nginx_dir` against security baseline policies."""
    if not nginx_dir.is_dir():
        return AuditReport(
            passed=False,
            checked_files=0,
            findings=[f"Nginx directory does not exist: {nginx_dir}"],
        )

    conf_files = sorted(nginx_dir.rglob("*.conf"))
    if not conf_files:
        return AuditReport(
            passed=False,
            checked_files=0,
            findings=[f"No .conf files found under {nginx_dir}"],
        )

    combined = "\n".join(p.read_text(encoding="utf-8") for p in conf_files)
    findings: list[str] = []

    if not re.search(r"\bserver_tokens\s+off\s*;", combined):
        findings.append("Missing 'server_tokens off;' directive.")

    if "limit_req_zone" not in combined:
        findings.append("Missing 'limit_req_zone' rate-limiting configuration.")

    for header in REQUIRED_HEADERS:
        if header not in combined:
            findings.append(f"Missing security header: {header}")

    for proto in FORBIDDEN_PROTOCOLS:
        if proto in combined:
            findings.append(f"Deprecated TLS/SSL protocol enabled: {proto.strip()}")

    if "Upgrade" not in combined or "Connection" not in combined:
        findings.append("Missing WebSocket Upgrade/Connection proxy headers.")

    return AuditReport(
        passed=len(findings) == 0,
        checked_files=len(conf_files),
        findings=findings,
    )
