import hashlib
from collections.abc import Mapping
from typing import Any

from .context import audit_request_context
from .models import AuditEvent

SENSITIVE_PARTS = ("password", "token", "secret", "authorization", "cookie")


def mask_sensitive(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {
            str(key): "***"
            if any(p in str(key).lower() for p in SENSITIVE_PARTS)
            else mask_sensitive(item)
            for key, item in value.items()
        }
    if isinstance(value, list | tuple):
        return [mask_sensitive(item) for item in value]
    return value


def record_audit(
    *,
    actor,
    action: str,
    entity_type: str,
    entity_id: object = "",
    old_values=None,
    new_values=None,
):
    context = audit_request_context.get() or {}
    ip = context.get("ip_address", "")
    anonymized_ip = hashlib.sha256(ip.encode()).hexdigest()[:32] if ip else ""
    return AuditEvent.objects.create(
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        old_values=mask_sensitive(old_values or {}),
        new_values=mask_sensitive(new_values or {}),
        request_id=context.get("request_id"),
        ip_address=anonymized_ip,
        user_agent=context.get("user_agent", "")[:256],
    )
