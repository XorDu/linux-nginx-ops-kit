# linux-nginx-ops-kit

Kit operativo de infraestructura Linux, Nginx, respaldos auditados de PostgreSQL y MongoDB, y diagnóstico de redes con validación automatizada en CI.

## Propósito

Reúne plantillas endurecidas de Nginx y systemd, scripts Bash auditables para respaldos con manifiestos SHA-256 y utilidades Python (`ops_audit`) para verificar integridad, políticas de configuración y conectividad real contra PostgreSQL y MongoDB.

## Estructura Inicial

```text
linux-nginx-ops-kit/
├── ops_audit/       # Auditoría de integridad SHA-256 y retención de respaldos
├── LICENSE
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

## Licencia

MIT License — Leonardo Conde (2026).
