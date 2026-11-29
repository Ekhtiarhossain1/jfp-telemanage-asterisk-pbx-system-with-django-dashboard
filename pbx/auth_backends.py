import secrets

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import BaseBackend

from .models import ClientProfile


class ExtensionClientBackend(BaseBackend):
    """Authenticate a client with the number and SIP password of its extension."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        extension_number = username or kwargs.get(get_user_model().USERNAME_FIELD)
        if not extension_number or password is None:
            return None

        profile = (
            ClientProfile.objects.select_related("user", "extension")
            .filter(
                extension__extension_number=str(extension_number).strip(),
                extension__is_active=True,
            )
            .first()
        )
        if not profile or profile.user.is_staff or not profile.user.is_active:
            return None
        if secrets.compare_digest(profile.extension.sip_password, password):
            return profile.user
        return None

    def get_user(self, user_id):
        return get_user_model().objects.filter(pk=user_id).first()
