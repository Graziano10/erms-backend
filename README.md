# ERMS backend

The authentication API exposes public registration at `POST /api/v1/auth/register/`
and the current authenticated user's safe profile at `GET /api/v1/auth/me/`.
Registration always creates an inactive `WORKER` in `PENDING` state; privileged
fields are rejected and activation or promotion is reserved for authorized
administrative operations. Passwords are validated by Django and stored with
Argon2. Configure the environment variables documented by the deployment before
running migrations or the server.

Operational hardening provides JSON request logs with correlation IDs, immutable
audit events, centralized safe API errors, and `/api/v1/health/live/` plus
`/api/v1/health/ready/`. Rate limits are configurable with `AUTH_REGISTER_RATE`,
`AUTH_LOGIN_RATE`, `AUTH_REFRESH_RATE`, `AUTH_CHANGE_PASSWORD_RATE`,
`WORKER_API_RATE`, `MANAGER_API_RATE`, and `ADMIN_API_RATE`. Django's local-memory
cache only coordinates throttles inside one process; production deployments must
configure a shared cache backend (for example Redis) for cross-process limits.
