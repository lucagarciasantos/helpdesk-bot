from rest_framework.routers import DefaultRouter

from .views import ChamadoViewSet

router = DefaultRouter()
router.register("chamados", ChamadoViewSet, basename="chamado")

urlpatterns = router.urls
