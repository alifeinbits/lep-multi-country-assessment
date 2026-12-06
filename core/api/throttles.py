from rest_framework.throttling import UserRateThrottle


class ReadThrottle(UserRateThrottle):
    scope = "read"


class WriteThrottle(UserRateThrottle):
    scope = "write"
