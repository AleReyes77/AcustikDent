"""Carga el contenido inicial. Se puede repetir: no toca lo que ya exista."""

from __future__ import annotations

import random
import uuid
from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandParser
from django.db import transaction
from django.utils import timezone

from apps.citas.agenda import horas_del_dia
from apps.citas.models import Cita, Cupon, Horario, Temporada
from apps.citas.servicios import Solicitud, _crear
from apps.clinica import contenido
from apps.clinica.models import Comodidad, Especialista, Material, Medio, Opinion, Tratamiento

# Recepción atiende la agenda: no cambia precios, ni cupones, ni usuarios.
RECEPCION = ("view_cita", "add_cita", "change_cita", "view_cierre", "add_cierre", "change_cierre",
             "view_horario", "view_tratamiento", "view_especialista")  # fmt: skip


class Command(BaseCommand):
    help = "Carga tratamientos, especialistas, horarios, galería, opiniones y permisos."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--demo", action="store_true", help="Agrega citas y cupón de muestra.")

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        if not Tratamiento.objects.exists():
            self._catalogo()
        self._grupos()
        if options["demo"] and not Cita.objects.exists():
            self._muestra()
        self.stdout.write("Contenido listo.")

    def _catalogo(self) -> None:
        por_slug = {
            datos["slug"]: Tratamiento.objects.create(
                orden=n, base=f"pieza-{datos['slug']}", **datos
            )
            for n, datos in enumerate(contenido.TRATAMIENTOS)
        }
        for n, ficha in enumerate(contenido.ESPECIALISTAS):
            datos = dict(ficha)
            atiende, horario = datos.pop("atiende"), datos.pop("horario")
            persona = Especialista.objects.create(orden=n, **datos)
            persona.tratamientos.set([por_slug[slug] for slug in atiende])
            for dia, desde, hasta in horario:
                Horario.objects.create(especialista=persona, dia=dia, desde=desde, hasta=hasta)
        for modelo, lista in (
            (Material, contenido.MATERIALES),
            (Comodidad, contenido.COMODIDADES),
            (Medio, contenido.GALERIA),
        ):
            for n, datos in enumerate(lista):
                modelo.objects.create(orden=n, **datos)
        for n, datos in enumerate(contenido.OPINIONES):
            Opinion.objects.create(
                orden=n, muestra=True, **{**datos, "tratamiento": por_slug[datos["tratamiento"]]}
            )

    def _grupos(self) -> None:
        recepcion, _ = Group.objects.get_or_create(name="Recepción")
        recepcion.permissions.set(Permission.objects.filter(codename__in=RECEPCION))
        direccion, _ = Group.objects.get_or_create(name="Dirección")
        direccion.permissions.set(
            Permission.objects.filter(content_type__app_label__in=["citas", "clinica"])
        )

    def _muestra(self) -> None:
        """Una agenda con movimiento, para que el calendario y el panel no se vean vacíos."""
        hoy, azar = timezone.localdate(), random.Random(7)  # noqa: S311
        Cupon.objects.get_or_create(
            codigo="SILENCIO",
            defaults={
                "descripcion": "Primera visita",
                "valor": Decimal(15),
                "hasta": hoy + timedelta(days=365),
                "usos_maximos": 500,
            },
        )
        Temporada.objects.get_or_create(
            nombre="Semanas tranquilas",
            defaults={
                "desde": hoy + timedelta(days=21),
                "hasta": hoy + timedelta(days=42),
                "factor": Decimal("0.90"),
            },
        )
        tratamientos = list(Tratamiento.objects.all())
        for n in range(90):
            tratamiento = azar.choice(tratamientos)
            dia = hoy + timedelta(days=int(azar.triangular(0, 40, 4)))
            if horas := horas_del_dia(tratamiento, None, dia):
                inicio = azar.choice(list(horas))
                pedido = Solicitud(
                    tratamiento=tratamiento,
                    inicio=inicio,
                    nombre=f"Paciente de muestra {n + 1}",
                    correo=f"muestra{n + 1}@example.com",
                    telefono="0000 0000",
                    envio=uuid.uuid4(),
                )
                # Sin pasar por `reservar`: estas citas no mandan correos.
                _crear(pedido, azar.choice(horas[inicio]))
