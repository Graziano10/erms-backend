from django.core.exceptions import ValidationError
from django.db import transaction

from apps.audit.services import record_audit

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
    old_status = target.status
    target.status = target_status
    target.is_active = target_status == User.Status.ACTIVE
    target.save(update_fields=("status", "is_active", "updated_at"))
    action = (
        "account.approved"
        if old_status == User.Status.PENDING
        else (
            "account.suspended"
            if target_status == User.Status.SUSPENDED
            else "account.activated"
        )
    )
    record_audit(
        actor=actor,
        action=action,
        entity_type="user",
        entity_id=target.pk,
        old_values={"status": old_status},
        new_values={"status": target_status},
    )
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
    old_role = target.role
    target.role = role
    target.is_staff = role == User.Role.ADMIN
    target.save(update_fields=("role", "is_staff", "updated_at"))
    record_audit(
        actor=actor,
        action="account.role_changed",
        entity_type="user",
        entity_id=target.pk,
        old_values={"role": old_role},
        new_values={"role": role},
    )
    return target
