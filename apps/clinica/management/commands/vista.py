"""Guarda el sitio como archivos, para verlo con Go Live o en cualquier alojamiento simple."""

from __future__ import annotations

import json
import shutil
from datetime import timedelta
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.citas.agenda import Agenda, quienes
from apps.citas.models import Temporada
from apps.clinica.models import Especialista, Tratamiento

GUION = '<script src="/vista.js" defer></script>'


def copiar(destino: Path) -> None:
    """Empieza de cero, para que no quede ninguna página retirada. Solo borra copias anteriores."""
    if destino.exists():
        if any(destino.iterdir()) and not (destino / "vista.js").exists():
            raise CommandError(f"{destino} tiene otros archivos. Elige una carpeta vacía.")
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    shutil.copy(settings.BASE_DIR / "scripts" / "vista.js", destino)
    shutil.copytree(settings.BASE_DIR / "static", destino / "static")


class Command(BaseCommand):
    help = "Guarda las páginas en vista/. No incluye el panel ni datos de pacientes."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--destino", default=settings.BASE_DIR / "vista", type=Path)

    def handle(self, *args: Any, **options: Any) -> None:
        destino: Path = options["destino"]
        copiar(destino)
        tratamientos = list(Tratamiento.objects.filter(visible=True))
        nombres = [f"clinica:{n}" for n in ("inicio", "privacidad", "creditos")]
        nombres += ["citas:reservar", "citas:buscar"]
        nombres += [f"cuentas:{n}" for n in ("entrar", "registro", "recuperar")]
        paginas = [reverse(n) for n in nombres] + [t.get_absolute_url() for t in tratamientos]
        cliente = Client()
        for pagina in paginas:
            html = cliente.get(pagina).content.decode()
            carpeta = destino / pagina.strip("/")
            carpeta.mkdir(parents=True, exist_ok=True)
            # Antes que el resto: así ya está listo cuando la interfaz pide datos.
            texto = html.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n{GUION}', 1)
            (carpeta / "index.html").write_text(texto, encoding="utf-8")
        datos = json.dumps(self._datos(tratamientos), separators=(",", ":"))
        (destino / "datos.json").write_text(datos, encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"{len(paginas)} páginas guardadas. Pulsa Go Live."))

    def _datos(self, tratamientos: list[Tratamiento]) -> dict[str, Any]:
        """Lo que la interfaz pediría a la API: horas libres y tarifas. Nada personal."""
        ahora, hoy = timezone.now(), timezone.localdate()
        dias = [hoy + timedelta(days=n) for n in range(settings.REGLAS.dias_de_agenda + 1)]
        personas = {e.pk: e for e in Especialista.objects.filter(visible=True)}
        agenda = Agenda.cargar(personas, dias[0], dias[-1])
        return {
            "especialistas": {e.slug: e.nombre for e in personas.values()},
            "tratamientos": {
                t.slug: {
                    "precio": float(t.precio),
                    "horas": {
                        personas[quien].slug: {
                            dia.isoformat(): [f"{timezone.localtime(h):%H:%M}" for h in horas]
                            for dia in dias
                            if (horas := agenda.horas(quien, dia, t.duracion, ahora))
                        }
                        for quien in quienes(t, None)
                    },
                }
                for t in tratamientos
            },
            "temporadas": [
                [t.desde.isoformat(), t.hasta.isoformat(), t.nombre, float(t.factor)]
                for t in Temporada.objects.filter(hasta__gte=hoy)
            ],
        }
