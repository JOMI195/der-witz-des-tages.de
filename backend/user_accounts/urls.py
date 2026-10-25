from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AccountsViewSet

router = DefaultRouter()
router.register(r"accounts", AccountsViewSet, basename="accounts")

urlpatterns = [
    path("", include(router.urls)),
]
