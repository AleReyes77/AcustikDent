"""Rutas del sitio."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from apps.citas.limites import limitar
from apps.clinica.mapa_del_sitio import MAPAS

urlpatterns = [
    path("", include("apps.clinica.urls")),
    path("", include("apps.citas.urls")),
    path("cuenta/", include("apps.cuentas.urls")),
    path("sitemap.xml", sitemap, {"sitemaps": MAPAS}, name="sitemap"),
    # Va antes que el panel: frena a quien prueba contraseñas.
    path("admin/login/", limitar("panel", limit=10, seconds=300)(admin.site.login)),
    path("admin/", admin.site.urls),
    # En producción los entrega Nginx.
    *static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT),
]
