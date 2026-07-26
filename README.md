# ERMS Backend

Enterprise Request Management System

Production-oriented REST API built with Django, Django REST Framework,
PostgreSQL and Docker following enterprise backend best practices.

------------------------------------------------------------------------

## Features

### Authentication & Authorization

- JWT Authentication
- Refresh Token Rotation
- Role-Based Access Control (RBAC)
- Object-Level Authorization
- IDOR Prevention

### Architecture

- Layered Architecture
- Service Layer
- Selector Pattern
- Domain Validators
- Optimistic Locking

### Security

- Enterprise Security Best Practices
- Audit Logging
- Transactional Operations
- API Rate Limiting

### Tooling

- Docker
- PostgreSQL
- OpenAPI (Swagger & ReDoc)
- Automated Tests

------------------------------------------------------------------------

# Quick Start (Docker)

The fastest way to run the project locally is with Docker.

## 1. Clone the repository

``` bash
git clone https://github.com/Graziano10/erms-backend.git
cd erms-backend
```

## 2. Create the environment file

Linux / macOS

``` bash
cp .env.example .env
```

Windows (PowerShell)

``` powershell
Copy-Item .env.example .env
```

Edit the environment variables if required.

## 3. Build and start the containers

``` bash
docker compose up --build
```

This starts:

-   Django Backend
-   PostgreSQL
-   pgAdmin

## 4. Apply database migrations

``` bash
docker compose exec backend python manage.py migrate
```

## 5. Generate demo data

``` bash
docker compose exec backend python manage.py seed_demo
```

## 6. Open Swagger

Open the interactive API documentation:

    http://127.0.0.1:8000/api/v1/docs/

------------------------------------------------------------------------

# Demo Data

Generate the demo dataset at any time:

``` bash
docker compose exec backend python manage.py seed_demo
```

The command is **idempotent**, meaning it can be executed multiple times
safely.

## Demo Accounts

  Role             Email                   Password
  ---------------- ----------------------- -----------
  Admin            `admin@example.com`     `pwd_123`
  Manager          `manager@example.com`   `pwd_123`
  Worker           `worker1@example.com`   `pwd_123`
  Worker           `worker2@example.com`   `pwd_123`
  Pending Worker   `pending@example.com`   `pwd_123`

### Login Example

``` http
POST /api/v1/auth/login/
Content-Type: application/json
```

``` json
{
  "email": "admin@example.com",
  "password": "pwd_123"
}
```

Use the returned access token:

``` http
Authorization: Bearer <access_token>
```

Example endpoints:

``` http
GET /api/v1/admin/dashboard/
GET /api/v1/manager/dashboard/
GET /api/v1/worker/dashboard/
```

The seed command also creates:

-   Default security groups (`ADMIN`, `MANAGER`, `WORKER`)
-   Sample requests
-   Multiple workflow states
-   Sample audit events

> **Note**
>
> Demo credentials are intended **only for local development**.

------------------------------------------------------------------------

# Architecture & Stack

## Technology

-   Python 3.12
-   Django 5
-   Django REST Framework
-   PostgreSQL
-   Simple JWT
-   Argon2
-   drf-spectacular
-   Docker

## Architecture

The project follows a layered architecture:

-   Views expose HTTP endpoints
-   Serializers validate input/output
-   Selectors perform read operations
-   Services implement business logic
-   Permissions enforce RBAC
-   Validators implement domain rules

Critical operations are transactional, use `select_for_update`, and
support optimistic locking through `expected_version`.

------------------------------------------------------------------------

# Manual Installation

``` bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Development:

``` text
DJANGO_SETTINGS_MODULE=config.settings.development
```

Production:

``` text
DJANGO_SETTINGS_MODULE=config.settings.production
```

------------------------------------------------------------------------

# Environment

Configuration is loaded entirely from environment variables.

Never commit `.env` files containing secrets.

Create a local `.env` from `.env.example`.

------------------------------------------------------------------------

# API

Base path:

    /api/v1/

Authentication:

-   JWT Bearer Authentication
-   Refresh Token Rotation
-   Refresh Token Blacklisting
-   Logout Token Revocation

Roles:

-   Worker
-   Manager
-   Admin

Workflow:

    DRAFT
      ↓
    PENDING
      ↓
    APPROVED / REJECTED / NEEDS_INFORMATION
      ↓
    COMPLETED

------------------------------------------------------------------------

# API Documentation

Available when `OPENAPI_DOCS_ENABLED=true`:

-   `/api/v1/schema/`
-   `/api/v1/docs/`
-   `/api/v1/redoc/`

------------------------------------------------------------------------

# Testing

``` bash
python manage.py check
python manage.py check --deploy
python manage.py makemigrations --check --dry-run

pytest
pytest --cov=apps --cov=config --cov-report=term-missing

ruff check .

docker compose config
```

------------------------------------------------------------------------

# Security

Implemented security mechanisms include:

- JWT Authentication
- Role-Based Access Control (RBAC)
- Object-Level Authorization
- IDOR Prevention
- Argon2 Password Hashing
- Audit Logging
- Optimistic Locking
- Transactional Operations
- Database Row Locking (`select_for_update`)
- API Rate Limiting
- CORS Allow-list
- HTTPS-ready Configuration

------------------------------------------------------------------------

# License

This project is intended for educational and portfolio purposes.
