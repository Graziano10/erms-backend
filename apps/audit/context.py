from contextvars import ContextVar

audit_request_context: ContextVar[dict | None] = ContextVar(
    "audit_request_context", default=None
)
