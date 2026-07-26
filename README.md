# ERMS Backend

Enterprise Request Management System (ERMS) is a production-oriented REST API built with **Django**, **Django REST Framework**, **PostgreSQL**, and **Docker**.

The project demonstrates enterprise backend development practices including layered architecture, secure authentication, role-based authorization, transactional business logic, audit logging, optimistic locking, automated testing, and OpenAPI documentation.

---

# Features

## Authentication & Authorization

- JWT Authentication
- Refresh Token Rotation
- Role-Based Access Control (RBAC)
- Object-Level Authorization
- IDOR Prevention

## Architecture

- Layered Architecture
- Service Layer
- Selector Pattern
- Domain Validators
- Optimistic Locking

## Security

- Audit Logging
- Transactional Operations
- Database Row Locking (`select_for_update`)
- API Rate Limiting
- Argon2 Password Hashing
- CORS Allow-list
- HTTPS-ready Configuration

## Developer Experience

- Docker
- PostgreSQL
- OpenAPI (Swagger & ReDoc)
- Automated Tests
- Ruff
- Pytest

---

# Technology Stack

| Category | Technology |
|-----------|------------|
| Language | Python 3.12 |
| Framework | Django 5 |
| API | Django REST Framework |
| Database | PostgreSQL |
| Authentication | Simple JWT |
| Password Hashing | Argon2 |
| API Documentation | drf-spectacular |
| Containerization | Docker |
| Testing | Pytest |
| Code Quality | Ruff |

---

# Project Architecture

The project follows a layered architecture designed to keep business logic isolated from HTTP concerns.

```
HTTP Request
      │
      ▼
 Views
      │
      ▼
 Serializers
      │
      ▼
 Services
      │
      ├────────► Validators
      │
      ├────────► Selectors
      │
      ▼
 Database
```

Business rules are implemented inside the Service Layer while Selectors are responsible for read operations only.

Critical operations are transactional, use database row locking (`select_for_update`) and support optimistic locking through `expected_version`.

---

# Quick Start

## Clone the repository

```bash
git clone https://github.com/Graziano10/erms-backend.git
cd erms-backend
```

## Create the environment file

Linux / macOS

```bash
cp .env.example .env
```

Windows (PowerShell)

```powershell
Copy-Item .env.example .env
```

Edit the environment variables if necessary.

---

## Build and start the containers

```bash
docker compose up --build -d
```

The application starts:

- Django Backend
- PostgreSQL
- pgAdmin

---

## Apply database migrations

```bash
docker compose exec backend python manage.py migrate
```

---

## Generate demo data

```bash
docker compose exec backend python manage.py seed_demo
```

# Demo Data

Generate the demo dataset at any time.

```bash
docker compose exec backend python manage.py seed_demo
```

The command is **idempotent**, meaning it can be executed safely multiple times.

## Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@example.com | pwd_123 |
| Manager | manager@example.com | pwd_123 |
| Worker | worker1@example.com | pwd_123 |
| Worker | worker2@example.com | pwd_123 |
| Pending Worker | pending@example.com | pwd_123 |

---

# API Documentation

Interactive API documentation is available after starting the application.

| Documentation | URL |
|---------------|-----|
| Swagger UI | http://127.0.0.1:8000/api/v1/docs/ |
| ReDoc | http://127.0.0.1:8000/api/v1/redoc/ |

Additional endpoint documentation is available in the `API.md` files.

---

## Login Example

```http
POST /api/v1/auth/login/
Content-Type: application/json
```

```json
{
  "email": "admin@example.com",
  "password": "pwd_123"
}
```

Use the returned access token:

```http
Authorization: Bearer <access_token>
```

Example protected endpoints:

```http
GET /api/v1/admin/dashboard/
GET /api/v1/manager/dashboard/
GET /api/v1/worker/dashboard/
```

The seed command also creates:

- Default security groups
- Sample requests
- Workflow states
- Audit events

> Demo credentials are intended for local development only.

---

# Environment

Application configuration is loaded entirely from environment variables.

Create a local `.env` file starting from `.env.example`.

Never commit secrets to the repository.

---

# Testing

Run the validation suite inside the backend container.

```bash
docker compose config

docker compose exec backend python manage.py check
docker compose exec backend python manage.py check --deploy
docker compose exec backend python manage.py makemigrations --check --dry-run

docker compose exec backend pytest -q
docker compose exec backend pytest --cov=apps --cov=config --cov-report=term-missing

docker compose exec backend ruff check .
```

---

# Security

Implemented security mechanisms include:

- JWT Authentication
- Refresh Token Rotation
- Role-Based Access Control (RBAC)
- Object-Level Authorization
- IDOR Prevention
- Audit Logging
- Argon2 Password Hashing
- Transactional Business Operations
- Optimistic Locking
- Database Row Locking (`select_for_update`)
- API Rate Limiting
- CORS Allow-list
- HTTPS-ready Configuration

---

# Roadmap

The following features are planned for future releases and are not yet part of the current implementation.

- [ ] CI/CD pipeline with GitHub Actions (optional Jenkins support)
- [ ] AWS S3 file storage
- [ ] Production deployment on AWS EC2
- [ ] Advanced search and filtering
- [ ] CSV, Excel and PDF data export
- [ ] Multi-Factor Authentication (MFA)
- [ ] Prometheus & Grafana monitoring
- [ ] Production-grade Docker configuration
- [ ] Preview environments for Pull Requests

# License

This repository is intended for educational purposes and as a portfolio project demonstrating enterprise backend engineering practices.