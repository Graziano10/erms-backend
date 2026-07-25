import logging

from rest_framework.throttling import ScopedRateThrottle

logger = logging.getLogger("security.authentication")


class SecurityScopedRateThrottle(ScopedRateThrottle):
    def throttle_failure(self):
        logger.warning(
            "authentication rate limit exceeded", extra={"event": "rate_limit"}
        )
        return super().throttle_failure()
