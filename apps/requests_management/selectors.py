from django.db.models import Count
from django.http import Http404

from .enums import RequestStatus, RequestType
from .models import Request

DASHBOARD_LIST_LIMIT = 10


def _complete_counts(queryset, field, choices):
    """Return a stable dashboard shape while letting the database do the counting."""
    found = dict(queryset.values_list(field).annotate(total=Count("id")))
    return {value.lower(): found.get(value, 0) for value in choices}


def request_summary(queryset):
    by_status = _complete_counts(queryset, "status", RequestStatus.values)
    return {"total": sum(by_status.values()), **by_status}


def request_type_counts(queryset):
    return _complete_counts(queryset, "request_type", RequestType.values)


def request_status_type_counts(queryset):
    rows = queryset.values("request_type", "status").annotate(total=Count("id"))
    result = {
        request_type.lower(): {status.lower(): 0 for status in RequestStatus.values}
        for request_type in RequestType.values
    }
    for row in rows:
        result[row["request_type"].lower()][row["status"].lower()] = row["total"]
    return result


def recent_requests(queryset, *, oldest_pending=False):
    if oldest_pending:
        queryset = queryset.filter(status=RequestStatus.PENDING).order_by("created_at")
    else:
        queryset = queryset.order_by("-created_at")
    return queryset[:DASHBOARD_LIST_LIMIT]


def requests_for_user(user):
    """Return only records visible to the caller; access is denied by default."""
    if not user.is_authenticated or not user.is_active:
        return Request.objects.none()
    if user.role in {user.Role.MANAGER, user.Role.ADMIN}:
        return Request.objects.all()
    return Request.objects.filter(requester=user)


def requests_for_worker(user):
    if not user.is_authenticated or not user.is_active or user.role != user.Role.WORKER:
        return Request.objects.none()
    return Request.objects.filter(requester=user)


def requests_for_manager(user):
    if (
        not user.is_authenticated
        or not user.is_active
        or user.role != user.Role.MANAGER
    ):
        return Request.objects.none()
    return Request.objects.filter(requester__role=user.Role.WORKER)


def requests_for_admin(user):
    if not user.is_authenticated or not user.is_active or user.role != user.Role.ADMIN:
        return Request.objects.none()
    return Request.objects.all()


def get_request_for_user(*, user, request_id):
    try:
        return requests_for_user(user).get(pk=request_id)
    except Request.DoesNotExist as exc:
        raise Http404 from exc
