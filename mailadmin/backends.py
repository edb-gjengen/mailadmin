from django_auth_ldap.backend import LDAPBackend


class ActiveOnlyMixin:
    """Refuse inactive users, as Django's ModelBackend does. django-auth-ldap returns a user
    whatever its is_active, which AUTH_LDAP_*_USER_FLAGS_BY_GROUP sets from dns-aktiv."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        user = super().authenticate(request, username=username, password=password, **kwargs)
        return user if user is not None and user.is_active else None

    def get_user(self, user_id):
        user = super().get_user(user_id)
        return user if user is not None and user.is_active else None


class LDAPUsernameBackend(ActiveOnlyMixin, LDAPBackend):
    settings_prefix = "AUTH_LDAP_U_"


class LDAPEmailBackend(ActiveOnlyMixin, LDAPBackend):
    settings_prefix = "AUTH_LDAP_E_"

    def get_or_build_user(self, username, ldap_user):  # noqa: ARG002
        """Name the Django user by the LDAP uid, not by the address the user logged in
        with, so both ways of logging in give the same user."""
        return super().get_or_build_user(ldap_user.attrs["uid"][0], ldap_user)
