from django.core.exceptions import ValidationError
from django.db import transaction

from apps.audit.models import AuditEvent

from .models import User
from .validators import validate_account_transition


def _ensure_admin(actor: User) -> None:
    if actor.role != User.Role.ADMIN or actor.status != User.Status.ACTIVE:
        raise ValidationError("Administrator privileges are required.")


def _protect_last_admin(target: User) -> None:
    if target.role != User.Role.ADMIN:
        return
    active_admins = list(
        User.objects.select_for_update().filter(
            role=User.Role.ADMIN, status=User.Status.ACTIVE, is_active=True
        )
    )
    remaining = (admin for admin in active_admins if admin.pk != target.pk)
    if not next(remaining, None):
        raise ValidationError("The last active administrator cannot be disabled.")


@transaction.atomic
def change_account_status(*, actor: User, user_id, target_status: str) -> User:
    _ensure_admin(actor)
    target = User.objects.select_for_update().get(pk=user_id)
    validate_account_transition(current=target.status, target=target_status)
    if target_status == User.Status.SUSPENDED:
        _protect_last_admin(target)
    target.status = target_status
    target.is_active = target_status == User.Status.ACTIVE
    target.save(update_fields=("status", "is_active", "updated_at"))
    AuditEvent.objects.create(actor=actor, action=f"USER_{target_status}:{target.pk}")
    return target


@transaction.atomic
def change_user_role(*, actor: User, user_id, role: str) -> User:
    _ensure_admin(actor)
    target = User.objects.select_for_update().get(pk=user_id)
    if target.pk == actor.pk:
        raise ValidationError("Administrators cannot change their own role.")
    if target.role == role:
        raise ValidationError("The account already has this role.")
    if target.role == User.Role.ADMIN:
        _protect_last_admin(target)
    target.role = role
    target.is_staff = role == User.Role.ADMIN
    target.save(update_fields=("role", "is_staff", "updated_at"))
    AuditEvent.objects.create(actor=actor, action=f"USER_ROLE_CHANGED:{target.pk}")
    return target
