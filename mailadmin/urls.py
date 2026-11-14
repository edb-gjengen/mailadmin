from django.urls import path
from rest_framework.routers import DefaultRouter

from mailadmin.views import (
    AliasesDeleteView,
    AliasesView,
    MyOrgUnitViewSet,
    MyUserViewSet,
    get_domains,
    index,
    lists,
)

urlpatterns = [
    path("", index, name="index"),
    path("lists/", lists, name="lists"),
]

# API
router = DefaultRouter()
router.register(r"api/me", MyUserViewSet, basename="me")
router.register(r"api/orgunits", MyOrgUnitViewSet, basename="ous")
urlpatterns += router.urls

urlpatterns += [
    path("api/aliases/", AliasesView.as_view(), name="aliases"),
    path("api/aliases/delete/", AliasesDeleteView.as_view(), name="aliases-delete"),
    path("api/domains/", get_domains, name="email-domains"),
]
