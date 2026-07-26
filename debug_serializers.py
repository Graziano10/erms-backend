import django

django.setup()

from rest_framework.serializers import ModelSerializer

import apps.audit.serializers
import apps.authentication.serializers
import apps.requests_management.api.dashboard_serializers
import apps.requests_management.api.worker.serializers
import apps.users.api.admin.serializers


def all_subclasses(base_class):
    seen = set()
    stack = list(base_class.__subclasses__())

    while stack:
        cls = stack.pop()

        if cls in seen:
            continue

        seen.add(cls)
        yield cls
        stack.extend(cls.__subclasses__())


for serializer_class in all_subclasses(ModelSerializer):
    module = serializer_class.__module__

    if not module.startswith("apps."):
        continue

    try:
        serializer_class().fields
    except Exception as exc:
        print(
            f"{module}.{serializer_class.__name__}\n"
            f"{type(exc).__name__}: {exc}\n"
            f"{'-' * 80}"
        )