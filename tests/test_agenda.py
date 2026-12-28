"""Qué horas se ofrecen."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta

import pytest
from django.utils import timezone
from pytest_django import DjangoAssertNumQueries

from apps.citas.agenda import cupos_por_dia, horas_del_dia, proxima_hora
from apps.citas.models import Cierre
from apps.citas.servicios import reservar
from apps.clinica.models import Especialista, Tratamiento
from tests.conftest import Pedir

Hora = Callable[..., datetime]


def test_la_cita_cabe_entera_en_el_horario(
    corona: Tratamiento, irene: Especialista, lunes: date, a_las: Hora
) -> None:
    horas = list(horas_del_dia(corona, irene, lunes))
    assert horas[0] == a_las(8)
    # La corona dura 90 minutos: la última empieza a tiempo para terminar en el horario.
    for hora in horas:
        fin = timezone.localtime(hora) + timedelta(minutes=90)
        assert any(
            h.desde <= timezone.localtime(hora).time() and fin.time() <= h.hasta
            for h in irene.horarios.filter(dia=0)
        )


def test_una_cita_quita_su_hora_y_la_pausa(pedir: Pedir, a_las: Hora, lunes: date) -> None:
    pedido = pedir()
    reservar(pedido)
    horas = horas_del_dia(pedido.tratamiento, pedido.especialista, lunes)
    # Ocupa de 10:00 a 11:30 más 15 minutos. Una cita de las 8:30 termina a las 10:00, sin pausa.
    assert a_las(8) in horas
    assert not {a_las(8, 30), a_las(9), a_las(10), a_las(11, 30)} & set(horas)


def test_sin_especialista_suma_a_quien_atienda(
    corona: Tratamiento, lunes: date, a_las: Hora
) -> None:
    horas = horas_del_dia(corona, None, lunes)
    assert len(horas[a_las(9)]) == 2
    assert len(horas[a_las(8)]) == 1


def test_un_cierre_de_la_clinica_vacia_el_dia(
    corona: Tratamiento, irene: Especialista, lunes: date, a_las: Hora
) -> None:
    Cierre.objects.create(desde=a_las(0), hasta=a_las(23, 59), motivo="Feriado")
    assert not horas_del_dia(corona, None, lunes)


def test_las_vacaciones_de_uno_no_cierran_a_los_demas(
    corona: Tratamiento, irene: Especialista, lunes: date, a_las: Hora
) -> None:
    Cierre.objects.create(
        especialista=irene, desde=a_las(0), hasta=a_las(23, 59), motivo="Vacaciones"
    )
    assert not horas_del_dia(corona, irene, lunes)
    assert horas_del_dia(corona, None, lunes)


@pytest.mark.parametrize("dias", [-1, 91, 4000])
def test_fuera_de_la_agenda_no_hay_horas(corona: Tratamiento, dias: int) -> None:
    assert not horas_del_dia(corona, None, timezone.localdate() + timedelta(days=dias))


def test_hoy_respeta_el_aviso_minimo(corona: Tratamiento) -> None:
    minimo = timezone.now() + timedelta(hours=3)
    assert all(hora >= minimo for hora in horas_del_dia(corona, None, timezone.localdate()))


def test_domingo_cerrado(corona: Tratamiento, lunes: date) -> None:
    assert not horas_del_dia(corona, None, lunes - timedelta(days=1))


def test_el_calendario_y_el_dia_cuentan_lo_mismo(pedir: Pedir, lunes: date) -> None:
    pedido = pedir()
    reservar(pedido)
    fin = lunes + timedelta(days=9)
    cupos = cupos_por_dia(pedido.tratamiento, None, lunes, fin)
    assert len(cupos) == 10
    for dia, libres in cupos.items():
        assert libres == len(horas_del_dia(pedido.tratamiento, None, dia))


def test_un_mes_entero_cuesta_pocas_consultas(
    corona: Tratamiento, lunes: date, django_assert_num_queries: DjangoAssertNumQueries
) -> None:
    with django_assert_num_queries(4):
        cupos_por_dia(corona, None, lunes, lunes + timedelta(days=30))


def test_la_proxima_hora_es_la_primera_libre(corona: Tratamiento) -> None:
    hora = proxima_hora(corona)
    assert hora is not None
    dia = timezone.localdate(hora)
    assert hora == min(horas_del_dia(corona, None, dia))
    hoy = timezone.localdate()
    antes = (hoy + timedelta(days=n) for n in range((dia - hoy).days))
    assert not any(horas_del_dia(corona, None, d) for d in antes)
