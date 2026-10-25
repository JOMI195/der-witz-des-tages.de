from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import WorkflowsViewSet

router = DefaultRouter()
router.register(r"workflows", WorkflowsViewSet, basename="workflows")

urlpatterns = [
    path("", include(router.urls)),
]
