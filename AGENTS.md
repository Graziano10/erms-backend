Project
Secure enterprise request-management backend built with Django, Django REST Framework and PostgreSQL.

Commands
Install dependencies:

pip install -r requirements.txt
Run checks:

python manage.py check
python manage.py makemigrations --check --dry-run
pytest
ruff check .
Architecture
Use:

serializers for API validation and representation;
selectors for database reads;
services for business operations;
permissions for RBAC;
validators for domain rules;
transaction.atomic for critical writes;
select_for_update for concurrent workflow transitions.
Security
Deny access by default.
Never trust roles or user IDs supplied by the client.
Prevent IDOR and mass assignment.
Never log passwords, tokens, cookies or authorization headers.
Use Argon2 through Django password APIs.
Keep Worker, Manager and Admin APIs separated.
Return 404 for inaccessible objects when appropriate.
Record privileged actions in the audit log.
Never hardcode secrets.
Scope restrictions
Do not add:

GitHub Actions;
CI/CD;
microservices;
Kubernetes;
frontend code;
WebSockets;
AI functionality.
Git
Do not commit unless explicitly requested.
Do not push directly to main.
Show the diff and test results after every task.
