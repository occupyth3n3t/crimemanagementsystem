from __future__ import annotations

from django.contrib.auth.models import AnonymousUser

from .models import Case


def user_can_access_case(user, case: Case) -> bool:
    if not user or isinstance(user, AnonymousUser) or not user.is_authenticated:
        return False
    if user.is_staff or user.is_superuser:
        return True
    return case.assigned_to.filter(pk=user.pk).exists()

