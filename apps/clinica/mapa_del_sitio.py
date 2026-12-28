from django.contrib.sitemaps import Sitemap
from django.db.models import QuerySet
from django.urls import reverse

from apps.clinica.models import Tratamiento


class Paginas(Sitemap):  # type: ignore[type-arg]
    def items(self) -> list[str]:
        return ["clinica:inicio", "citas:reservar", "clinica:privacidad", "clinica:creditos"]

    def location(self, item: str) -> str:
        return reverse(item)


class Tratamientos(Sitemap):  # type: ignore[type-arg]
    def items(self) -> QuerySet[Tratamiento]:
        return Tratamiento.objects.filter(visible=True)


MAPAS = {"paginas": Paginas, "tratamientos": Tratamientos}
