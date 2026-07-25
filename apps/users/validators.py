from django.core.exceptions import ValidationError

from .models import User


def validate_account_transition(*, current: str, target: str) -> None:
    allowed = {
        User.Status.PENDING: {User.Status.ACTIVE},
        User.Status.ACTIVE: {User.Status.SUSPENDED},
        User.Status.SUSPENDED: {User.Status.ACTIVE},
    }
    if target not in allowed.get(current, set()):
        raise ValidationError(f"Invalid account transition: {current} to {target}.")
