from pathlib import Path

from ops_audit.nginx_audit import audit_nginx_directory

REPO_NGINX_DIR = Path(__file__).resolve().parent.parent / "nginx"


def test_repo_nginx_configs_pass_security_audit():
    report = audit_nginx_directory(REPO_NGINX_DIR)
    assert report.passed is True, f"Findings: {report.findings}"
    assert report.checked_files >= 4


def test_audit_fails_on_missing_directory(tmp_path: Path):
    report = audit_nginx_directory(tmp_path / "does-not-exist")
    assert report.passed is False
    assert report.checked_files == 0


def test_audit_detects_deprecated_tls_and_missing_headers(tmp_path: Path):
    bad_conf = tmp_path / "bad.conf"
    bad_conf.write_text(
        "server { ssl_protocols TLSv1 TLSv1.1 TLSv1.2; }\n",
        encoding="utf-8",
    )
    report = audit_nginx_directory(tmp_path)
    assert report.passed is False
    assert any("server_tokens off" in f for f in report.findings)
    assert any("Deprecated TLS/SSL" in f for f in report.findings)
    assert any("X-Content-Type-Options" in f for f in report.findings)


def test_audit_detects_missing_rate_limiting(tmp_path: Path):
    conf = tmp_path / "partial.conf"
    conf.write_text(
        "\n".join(
            [
                "server_tokens off;",
                "add_header X-Content-Type-Options nosniff;",
                "add_header X-Frame-Options SAMEORIGIN;",
                "add_header Referrer-Policy strict-origin;",
                "add_header Strict-Transport-Security max-age=31536000;",
                "proxy_set_header Upgrade $http_upgrade;",
                "proxy_set_header Connection upgrade;",
            ]
        ),
        encoding="utf-8",
    )
    report = audit_nginx_directory(tmp_path)
    assert report.passed is False
    assert any("limit_req_zone" in f for f in report.findings)


def test_audit_passes_when_all_policies_present(tmp_path: Path):
    conf = tmp_path / "good.conf"
    conf.write_text(
        "\n".join(
            [
                "server_tokens off;",
                "limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;",
                "ssl_protocols TLSv1.2 TLSv1.3;",
                "add_header X-Content-Type-Options nosniff;",
                "add_header X-Frame-Options SAMEORIGIN;",
                "add_header Referrer-Policy strict-origin;",
                "add_header Strict-Transport-Security max-age=31536000;",
                "proxy_set_header Upgrade $http_upgrade;",
                "proxy_set_header Connection upgrade;",
            ]
        ),
        encoding="utf-8",
    )
    report = audit_nginx_directory(tmp_path)
    assert report.passed is True
    assert report.findings == []
