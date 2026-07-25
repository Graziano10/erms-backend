# ERMS backend

ERMS is a security-focused enterprise request-management REST API. It keeps the
Worker, Manager, and Admin surfaces separate and supports leave, office-work,
company-vehicle, hourly-permission, and training requests.

## Architecture and stack

- Python 3.12, Django 5, Django REST Framework, PostgreSQL, Simple JWT, Argon2,
  and drf-spectacular.
- Serializers validate API input, selectors scope reads, services perform
  business changes, permissions enforce RBAC, and validators encode domain rules.
- Critical workflow and account changes are atomic and lock rows with
  `select_for_update`; clients also supply `expected_version` to detect stale
  transitions.
- Audit events record privileged operations without storing credentials or tokens.

## Installation

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Set `DJANGO_SETTINGS_MODULE=config.settings.development` for local development.
Production should use `config.settings.production`.

## Environment

The application reads configuration only from the environment. Never commit an
`.env` file containing secrets.

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Long, random Django/JWT signing secret (50+ characters in production) |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated accepted hosts |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Database credentials |
| `POSTGRES_HOST`, `POSTGRES_PORT` | Database endpoint |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Explicit comma-separated browser origins |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Explicit trusted CSRF origins |
| `DJANGO_SECURE_SSL_REDIRECT`, `DJANGO_HSTS_SECONDS` | Transport hardening |
| `JWT_ACCESS_TOKEN_LIFETIME_MINUTES`, `JWT_REFRESH_TOKEN_LIFETIME_DAYS` | Token lifetimes |
| `AUTH_*_RATE`, `WORKER_API_RATE`, `MANAGER_API_RATE`, `ADMIN_API_RATE` | Rate limits |
| `OPENAPI_DOCS_ENABLED` | Enables schema and documentation routes; defaults off in base/production and on in development |

Use a shared production cache (for example Redis) so rate limits apply across all
processes; the default local-memory cache only coordinates one process.

## API, roles, and workflow

All routes are under `/api/v1/`. Registration creates an inactive, pending Worker;
only an Admin may approve accounts or change roles. Login returns Bearer access and
rotating refresh JWTs. Refresh tokens are blacklisted after rotation and logout.

Workers can create and see only their own requests. Managers can review requests
and access Worker summaries. Admins manage accounts and have global dashboards,
request visibility, and audit access. Object lookups are scoped before retrieval
to prevent IDOR.

The main request flow is `DRAFT -> PENDING -> APPROVED/REJECTED/NEEDS_INFORMATION`.
Information can be provided and resubmitted, approved requests can be completed,
and only permitted states can be cancelled. Invalid or stale transitions return
HTTP 409. Request detail payloads are type-specific and validated by allow-list.

Examples (placeholder values only):

```http
POST /api/v1/auth/register/
Content-Type: application/json

{"email":"worker@example.invalid","first_name":"Example","last_name":"Worker","password":"correct-horse-placeholder","password_confirmation":"correct-horse-placeholder"}
```

```http
GET /api/v1/worker/requests/?status=PENDING&page=1&page_size=25
Authorization: Bearer <access-token>
```

API errors use a stable JSON error envelope. Depending on the operation, clients
must handle 400 validation failures, 401 authentication failures, 403 role denial,
404 inaccessible/missing objects, 409 workflow conflicts, and 429 throttling.

## OpenAPI

When `OPENAPI_DOCS_ENABLED=true`:

- schema: `GET /api/v1/schema/`
- Swagger UI: `GET /api/v1/docs/`
- ReDoc: `GET /api/v1/redoc/`

The schema describes Bearer JWT authentication, serializers (including read-only
and write-only fields), filters, pagination, dashboards, health probes, role-based
surfaces, request types, workflow conflicts, and standard API errors. Documentation
examples use placeholders only. Documentation is disabled by default in production
so a deployment cannot expose it merely by enabling `DEBUG`.

## Tests and quality checks

```bash
python manage.py check
python manage.py check --deploy
python manage.py makemigrations --check --dry-run
pytest
pytest --cov=apps --cov=config --cov-report=term-missing
ruff check .
docker compose config
```

The test suite covers authentication, Argon2, refresh rotation and blacklist,
logout, RBAC and object isolation, all request types, workflow concurrency, audit,
safe logging, throttling, health checks, dashboards, and schema exposure.

## Docker

Create a local `.env`, then run:

```bash
docker compose config
docker compose up --build
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py createsuperuser
```

## Security decisions and known limitations

Access is denied by default; client-supplied roles and ownership are never trusted;
input serializers reject unexpected privileged fields; CORS is allow-list only;
passwords use Django's Argon2 hasher; logs redact sensitive headers and bodies; and
production disables `DEBUG`, requires hosts and a strong secret, redirects HTTPS,
and enables secure cookies and HSTS.

The API does not provide a frontend, WebSockets, background processing, or file
storage. Readiness requires PostgreSQL. Rate limiting requires a shared cache in a
multi-process deployment. Schema pages load their UI assets according to
drf-spectacular's configured distribution and may require network access in a
browser unless those assets are self-hosted.
