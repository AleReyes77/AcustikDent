from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import date, datetime, time, timedelta
from typing import Any
from uuid import uuid4

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone

from apps.citas.servicios import Solicitud
from apps.clinica.models import Especialista, Tratamiento

Pedir = Callable[..., Solicitud]
Datos = Callable[..., dict[str, Any]]


@pytest.fixture(autouse=True)
def cache_limpia() -> Iterator[None]:
    """Los límites de intentos viven en la caché: cada prueba empieza de cero."""
    cache.clear()
    yield


@pytest.fixture
def clinica(db: None) -> None:
    call_command("poblar", verbosity=0)


@pytest.fixture
def lunes() -> date:
    """Un lunes con agenda abierta, a más de una semana."""
    hoy = timezone.localdate()
    return hoy + timedelta(days=14 - hoy.weekday())


@pytest.fixture
def a_las(lunes: date) -> Callable[..., datetime]:
    def armar(hora: int, minuto: int = 0, dia: date | None = None) -> datetime:
        return timezone.make_aware(datetime.combine(dia or lunes, time(hora, minuto)))

    return armar


@pytest.fixture
def corona(clinica: None) -> Tratamiento:
    return Tratamiento.objects.get(slug="corona")


@pytest.fixture
def irene(clinica: None) -> Especialista:
    return Especialista.objects.get(slug="irene-solorzano")


@pytest.fixture
def pedir(corona: Tratamiento, irene: Especialista, a_las: Callable[..., datetime]) -> Pedir:
    """Una solicitud correcta, a la que cada prueba le cambia lo que necesita."""

    def armar(**cambios: Any) -> Solicitud:
        datos: dict[str, Any] = {
            "tratamiento": corona,
            "especialista": irene,
            "inicio": a_las(10),
            "nombre": "Ana Prueba",
            "correo": "ana@example.com",
            "telefono": "8888 0000",
            "envio": uuid4(),
        }
        return Solicitud(**{**datos, **cambios})

    return armar


@pytest.fixture
def datos(clinica: None, a_las: Callable[..., datetime]) -> Datos:
    """Lo que manda el formulario."""

    def armar(**cambios: Any) -> dict[str, Any]:
        base = {
            "tratamiento": "corona",
            "especialista": "irene-solorzano",
            "inicio": a_las(10).isoformat(),
            "nombre": "Ana Prueba",
            "correo": "ana@example.com",
            "telefono": "8888 0000",
            "envio": str(uuid4()),
            "acepto": "1",
        }
        return {**base, **cambios}

    return armar
