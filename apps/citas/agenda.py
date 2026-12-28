"""Qué horas están libres. Siempre se calcula con la agenda del momento, sin caché."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from math import ceil

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from apps.citas.models import Casilla, Cierre, Horario
from apps.clinica.models import Especialista, Tratamiento

PASO = timedelta(minutes=settings.REGLAS.minutos_por_casilla)


@dataclass(slots=True)
class Agenda:
    """Todo lo necesario para responder por un rango de fechas con solo tres consultas."""

    horarios: dict[tuple[int, int], list[tuple[time, time]]]
    cierres: list[tuple[int | None, datetime, datetime]]
    ocupadas: dict[int, set[datetime]] = field(default_factory=lambda: defaultdict(set))

    @classmethod
    def cargar(cls, especialistas: Iterable[int], desde: date, hasta: date) -> Agenda:
        ids = list(especialistas)
        inicio, fin = _al_empezar(desde), _al_empezar(hasta + timedelta(days=1))
        horarios: dict[tuple[int, int], list[tuple[time, time]]] = defaultdict(list)
        for quien, dia, abre, cierra in Horario.objects.filter(especialista__in=ids).values_list(
            "especialista_id", "dia", "desde", "hasta"
        ):
            horarios[quien, dia].append((abre, cierra))
        cierres = Cierre.objects.filter(desde__lt=fin, hasta__gt=inicio).filter(
            Q(especialista=None) | Q(especialista__in=ids)
        )
        agenda = cls(horarios, list(cierres.values_list("especialista_id", "desde", "hasta")))
        ocupadas = Casilla.objects.filter(
            especialista__in=ids, inicio__gte=inicio, inicio__lt=fin
        ).values_list("especialista_id", "inicio")
        for quien, momento in ocupadas:
            agenda.ocupadas[quien].add(momento)
        return agenda

    def horas(
        self, quien: int, dia: date, minutos: int, ahora: datetime, aviso: int | None = None
    ) -> list[datetime]:
        reglas = settings.REGLAS
        minimo = ahora + timedelta(hours=reglas.horas_de_aviso if aviso is None else aviso)
        if dia > timezone.localdate(ahora) + timedelta(days=reglas.dias_de_agenda):
            return []
        libres = []
        for abre, cierra in self.horarios.get((quien, dia.weekday()), []):
            inicio, limite = _en(dia, abre), _en(dia, cierra)
            while inicio + timedelta(minutes=minutos) <= limite:
                if inicio >= minimo and self._libre(quien, inicio, minutos):
                    libres.append(inicio)
                inicio += timedelta(minutes=reglas.minutos_entre_opciones)
        return sorted(libres)

    def _libre(self, quien: int, inicio: datetime, minutos: int) -> bool:
        fin = inicio + timedelta(minutes=minutos)
        if any(c in (None, quien) and desde < fin and hasta > inicio
               for c, desde, hasta in self.cierres):  # fmt: skip
            return False
        return self.ocupadas[quien].isdisjoint(casillas(inicio, minutos))


def _al_empezar(dia: date) -> datetime:
    return _en(dia, time.min)


def _en(dia: date, hora: time) -> datetime:
    return timezone.make_aware(datetime.combine(dia, hora))


def casillas(inicio: datetime, minutos: int) -> list[datetime]:
    """Las casillas que ocupa una cita, con la pausa para preparar la cabina."""
    total = minutos + settings.REGLAS.minutos_de_pausa
    return [inicio + PASO * n for n in range(ceil(total / settings.REGLAS.minutos_por_casilla))]


def quienes(tratamiento: Tratamiento, especialista: Especialista | None) -> list[int]:
    atienden = tratamiento.especialistas.filter(visible=True)
    if especialista is not None:
        atienden = atienden.filter(pk=especialista.pk)
    return list(atienden.values_list("pk", flat=True))


def horas_del_dia(
    tratamiento: Tratamiento,
    especialista: Especialista | None,
    dia: date,
    aviso: int | None = None,
) -> dict[datetime, list[int]]:
    """Cada hora libre y quiénes pueden atender a esa hora."""
    ids, ahora = quienes(tratamiento, especialista), timezone.now()
    agenda = Agenda.cargar(ids, dia, dia)
    horas: dict[datetime, list[int]] = defaultdict(list)
    for quien in ids:
        for hora in agenda.horas(quien, dia, tratamiento.duracion, ahora, aviso):
            horas[hora].append(quien)
    return dict(sorted(horas.items()))


def cupos_por_dia(
    tratamiento: Tratamiento, especialista: Especialista | None, desde: date, hasta: date
) -> dict[date, int]:
    """Cuántas horas distintas quedan libres cada día."""
    ids, ahora = quienes(tratamiento, especialista), timezone.now()
    agenda = Agenda.cargar(ids, desde, hasta)
    dias = (desde + timedelta(days=n) for n in range((hasta - desde).days + 1))
    return {
        dia: len({h for q in ids for h in agenda.horas(q, dia, tratamiento.duracion, ahora)})
        for dia in dias
    }


def proxima_hora(tratamiento: Tratamiento, dias: int = 30) -> datetime | None:
    ids, ahora = quienes(tratamiento, None), timezone.now()
    hoy = timezone.localdate(ahora)
    agenda = Agenda.cargar(ids, hoy, hoy + timedelta(days=dias))
    for n in range(dias + 1):
        dia = hoy + timedelta(days=n)
        if horas := [h for q in ids for h in agenda.horas(q, dia, tratamiento.duracion, ahora)]:
            return min(horas)
    return None
