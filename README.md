# linux-nginx-ops-kit

[![CI](https://github.com/XorDu/linux-nginx-ops-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/XorDu/linux-nginx-ops-kit/actions/workflows/ci.yml)

Kit operativo de infraestructura Linux, Nginx, respaldos auditados de PostgreSQL y MongoDB, y diagnóstico de redes con validación automatizada en CI.

## Matriz de Componentes

| Componente | Archivo / Ruta | Propósito |
| :--- | :--- | :--- |
| Nginx Proxy Reverso | `nginx/conf.d/reverse-proxy-app.conf` | Upstream keepalive, `limit_req_zone` (API/Auth), WebSocket, gzip, `/health` |
| Nginx Seguridad & TLS | `nginx/snippets/` | Cabeceras OWASP, HSTS, CSP, TLS 1.2/1.3 |
| Unidad systemd | `systemd/webapp-hardened.service` | `NoNewPrivileges`, `ProtectSystem=strict`, `PrivateTmp`, `MemoryMax=512M` |
| Firewall UFW | `security/ufw-baseline.sh` | Política base SSH/HTTP/HTTPS con `--dry-run` |
| Respaldo PostgreSQL | `scripts/backup_postgres.sh` | `pg_dump --format=custom`, manifiesto `.sha256`, verificación y retención |
| Respaldo MongoDB | `scripts/backup_mongodb.sh` | `mongodump --archive --gzip`, manifiesto `.sha256`, verificación y retención |
| Diagnóstico de Red | `scripts/net_diag.sh` | DNS, TCP, latencia HTTP y expiración de certificado TLS (`--json`) |
| Auditoría & Sondas Python | `ops_audit/` | CLI y módulos para SHA-256, políticas Nginx y sondas en vivo PostgreSQL/MongoDB |

## Checklist de Seguridad

- `server_tokens off;` habilitado en la configuración global de Nginx.
- Protocolos obsoletos (`SSLv3`, `TLSv1`, `TLSv1.1`) deshabilitados.
- Limitación de tasa (`limit_req_zone`) diferenciada para `/api/auth/` y `/api/`.
- Cabeceras de seguridad (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Strict-Transport-Security`, `Content-Security-Policy`).
- Scripts Bash con `set -euo pipefail`, comillas seguras y validados con `shellcheck`.

## Uso de la CLI (`ops_audit`)

```bash
pip install -r requirements.txt -r requirements-dev.txt

# Auditar políticas de seguridad Nginx
python -m ops_audit verify-nginx nginx/

# Generar y verificar manifiesto SHA-256
python -m ops_audit checksum /var/backups/postgres/pg_backup.dump
python -m ops_audit checksum /var/backups/postgres/pg_backup.dump.sha256 --verify

# Sonda en vivo PostgreSQL y MongoDB
python -m ops_audit probe-postgres "postgresql://user:pass@localhost:5432/appdb"
python -m ops_audit probe-mongodb "mongodb://localhost:27017"
```

## Uso de Scripts Bash

```bash
# Modo simulación (--dry-run)
bash security/ufw-baseline.sh --dry-run
bash scripts/backup_postgres.sh --dry-run
bash scripts/backup_mongodb.sh --dry-run

# Diagnóstico de red en JSON
bash scripts/net_diag.sh localhost 80 --json
```

## Pruebas Locales

```bash
python -m pytest -v
```

En GitHub Actions CI, la suite ejecuta adicionalmente `shellcheck`, `nginx -t` contra `nginx:1.27-alpine`, `ruff check`, y sondas en vivo contra contenedores `postgres:16-alpine` y `mongo:7`.

## Licencia

MIT License — Leonardo Conde (2026).
