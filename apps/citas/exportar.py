"""Citas en una hoja de cálculo."""

from __future__ import annotations

import csv
from collections.abc import Iterable

from django.http import HttpResponse
from django.utils import timezone

from apps.citas.models import Cita

COLUMNAS = ("código", "estado", "día", "hora", "minutos", "tratamiento", "especialista", "nombre",
            "correo", "teléfono", "nota", "precio", "temporada", "ajuste", "cupón", "descuento",
            "total", "pagado", "saldo")  # fmt: skip


def seguro(texto: str) -> str:
    """Excel ejecuta lo que empieza por estos signos: un apóstrofo lo deja como texto."""
    return f"'{texto}" if texto.startswith(("=", "+", "-", "@", "\t", "\r")) else texto


def citas_csv(citas: Iterable[Cita]) -> HttpResponse:
    respuesta = HttpResponse(content_type="text/csv; charset=utf-8")
    nombre = f"citas-{timezone.localdate():%Y-%m-%d}.csv"
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre}"'
    respuesta.write("\ufeff")  # sin esta marca, Excel estropea las tildes
    hoja = csv.writer(respuesta)
    hoja.writerow(COLUMNAS)
    for cita in citas:
        inicio = timezone.localtime(cita.inicio)
        hoja.writerow(
            [
                cita.codigo,
                cita.get_estado_display(),
                f"{inicio:%Y-%m-%d}",
                f"{inicio:%H:%M}",
                round((cita.fin - cita.inicio).total_seconds() / 60),
                cita.tratamiento.nombre,
                cita.especialista.nombre,
                seguro(cita.nombre),
                seguro(cita.correo),
                seguro(cita.telefono),
                seguro(cita.nota),
                cita.base,
                cita.temporada,
                cita.ajuste,
                cita.cupon.codigo if cita.cupon else "",
                cita.descuento,
                cita.total,
                cita.pagado,
                cita.saldo,
            ]
        )
    return respuesta
