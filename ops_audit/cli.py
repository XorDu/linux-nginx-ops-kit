"""CLI entry point for ops_audit utilities."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ops_audit.checksum import plan_retention_prune, verify_manifest, write_manifest
from ops_audit.db_probe import probe_mongodb, probe_postgres
from ops_audit.nginx_audit import audit_nginx_directory


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ops_audit",
        description="Operational auditing, checksum, and database probe CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_nginx = sub.add_parser("verify-nginx", help="Audit Nginx config directory.")
    p_nginx.add_argument("directory", type=Path)

    p_csum = sub.add_parser("checksum", help="Write or verify a SHA-256 manifest.")
    p_csum.add_argument("path", type=Path)
    p_csum.add_argument("--verify", action="store_true")

    p_prune = sub.add_parser("prune-backups", help="Compute backup retention plan.")
    p_prune.add_argument("directory", type=Path)
    p_prune.add_argument("--pattern", default="*.dump")
    p_prune.add_argument("--keep", type=int, default=7)

    p_pg = sub.add_parser("probe-postgres", help="Probe live PostgreSQL instance.")
    p_pg.add_argument("dsn")

    p_mg = sub.add_parser("probe-mongodb", help="Probe live MongoDB instance.")
    p_mg.add_argument("uri")
    p_mg.add_argument("--db-name", default="ops_audit_probe")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "verify-nginx":
        report = audit_nginx_directory(args.directory)
        print(
            json.dumps(
                {
                    "passed": report.passed,
                    "checked_files": report.checked_files,
                    "findings": report.findings,
                }
            )
        )
        return 0 if report.passed else 1

    if args.command == "checksum":
        if args.verify:
            ok, errors = verify_manifest(args.path)
            print(json.dumps({"ok": ok, "errors": errors}))
            return 0 if ok else 1
        manifest = write_manifest(args.path)
        print(json.dumps({"manifest": str(manifest)}))
        return 0

    if args.command == "prune-backups":
        plan = plan_retention_prune(
            args.directory, pattern=args.pattern, keep_latest=args.keep
        )
        print(
            json.dumps(
                {
                    "keep": [str(p) for p in plan.keep],
                    "prune": [str(p) for p in plan.prune],
                }
            )
        )
        return 0

    if args.command == "probe-postgres":
        res = probe_postgres(args.dsn)
        print(json.dumps(res.to_dict()))
        return 0 if res.ok else 1

    if args.command == "probe-mongodb":
        res = probe_mongodb(args.uri, db_name=args.db_name)
        print(json.dumps(res.to_dict()))
        return 0 if res.ok else 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
