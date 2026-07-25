# ERMS backend

The authentication API exposes public registration at `POST /api/v1/auth/register/`
and the current authenticated user's safe profile at `GET /api/v1/auth/me/`.
Registration always creates an inactive `WORKER` in `PENDING` state; privileged
fields are rejected and activation or promotion is reserved for authorized
administrative operations. Passwords are validated by Django and stored with
Argon2. Configure the environment variables documented by the deployment before
running migrations or the server.
