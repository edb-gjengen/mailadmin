import re

from rest_framework import permissions

from mailadmin.serializers import AliasSerializer


class SourcePrefixOwner(permissions.BasePermission):
    """Ref: http://www.django-rest-framework.org/api-guide/permissions"""

    def has_permission(self, request, view):
        assert hasattr(view, "user_prefixes")  # noqa: S101

        # Read permissions (GET, HEAD or OPTIONS) are allowed for all authenticated request
        if request.method in permissions.SAFE_METHODS or request.method not in [
            "DELETE",
            "POST",
        ]:
            return True

        if request.user.is_superuser:
            return True

        serializer = AliasSerializer(data=request.data, many=True)

        if not serializer.is_valid():
            return True  # Skip auth if not valid data

        # An empty expression would match every address
        regexp = view.user_prefixes(request).as_regex()
        if not regexp:
            return False

        # All source adresses should match the prefix regexp
        return all(re.search(regexp, alias["source"], re.IGNORECASE) is not None for alias in serializer.validated_data)
