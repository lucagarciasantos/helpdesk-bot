from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import ChamadoViewSet, dialogflow_webhook

router = DefaultRouter()
router.register("chamados", ChamadoViewSet, basename="chamado")

urlpatterns = [
    path("webhook/", dialogflow_webhook, name="dialogflow-webhook"),
    *router.urls,
]
