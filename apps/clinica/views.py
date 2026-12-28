"""Las páginas públicas."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_safe

from apps.clinica.models import (
    Comodidad,
    Especialista,
    Material,
    Medio,
    Opinion,
    Tratamiento,
)
from apps.clinica.senales import CLAVE


def portada() -> dict[str, Any]:
    """Lo que muestra la portada. Se guarda en caché y se olvida al editar algo en el panel."""
    datos: dict[str, Any] | None = cache.get(CLAVE)
    if datos is None:
        datos = {
            "tratamientos": list(Tratamiento.objects.filter(visible=True)),
            "especialistas": list(
                Especialista.objects.filter(visible=True).prefetch_related("tratamientos")
            ),
            "materiales": list(Material.objects.filter(visible=True)),
            "comodidades": list(Comodidad.objects.filter(visible=True)),
            "galeria": list(Medio.objects.filter(visible=True)),
            "opiniones": list(Opinion.objects.filter(visible=True).select_related("tratamiento")),
        }
        cache.set(CLAVE, datos, 3600)
    return datos


@require_safe
def inicio(request: HttpRequest) -> HttpResponse:
    return render(request, "clinica/inicio.html", portada())


@require_safe
def tratamiento(request: HttpRequest, slug: str) -> HttpResponse:
    elegido = get_object_or_404(Tratamiento, slug=slug, visible=True)
    todos = portada()["tratamientos"]
    lugar = next((n for n, t in enumerate(todos) if t.pk == elegido.pk), 0)
    contexto = {
        "tratamiento": elegido,
        "especialistas": elegido.especialistas.filter(visible=True),
        "siguiente": todos[(lugar + 1) % len(todos)],
    }
    return render(request, "clinica/tratamiento.html", contexto)


@lru_cache(maxsize=1)
def _creditos() -> dict[str, Any]:
    ruta = Path(__file__).parent / "creditos.json"
    datos: dict[str, Any] = json.loads(ruta.read_text(encoding="utf-8"))
    return datos


@require_safe
def creditos(request: HttpRequest) -> HttpResponse:
    return render(request, "clinica/creditos.html", _creditos())


@require_safe
def privacidad(request: HttpRequest) -> HttpResponse:
    return render(request, "clinica/privacidad.html")


@require_safe
def salud(request: HttpRequest) -> HttpResponse:
    """Para Docker y el balanceador: comprueba que la base de datos responde."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return HttpResponse("ok", content_type="text/plain")


@require_safe
def robots(request: HttpRequest) -> HttpResponse:
    lineas = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /cita/",
        "Disallow: /cuenta/",
        "Disallow: /api/",
        f"Sitemap: {settings.SITE_URL}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lineas) + "\n", content_type="text/plain")
