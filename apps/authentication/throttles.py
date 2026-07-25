import logging

from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle

logger = logging.getLogger("security.authentication")


class SecurityScopedRateThrottle(ScopedRateThrottle):
    def throttle_failure(self):
        logger.warning(
            "authentication rate limit exceeded", extra={"event": "rate_limit"}
        )
        return super().throttle_failure()


class RoleRateThrottle(UserRateThrottle):
    def allow_request(self, request, view):
        role = getattr(request.user, "role", "").lower()
        if role not in {"worker", "manager", "admin"}:
            return True
        self.scope = f"{role}_api"
        self.rate = self.get_rate()
        self.num_requests, self.duration = self.parse_rate(self.rate)
        return super().allow_request(request, view)

    def throttle_failure(self):
        logger.warning("api rate limit exceeded", extra={"event": "rate_limit"})
        return super().throttle_failure()
