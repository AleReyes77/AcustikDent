"""Reservar, mover y cancelar. Aquí vive la garantía de no dar dos veces la misma hora."""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.core import mail
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.utils import timezone
from pytest_django import DjangoCaptureOnCommitCallbacks

from apps.citas import servicios
from apps.citas.models import Casilla, Cita
from apps.citas.servicios import (
    FueraDePlazo,
    HoraOcupada,
    Solicitud,
    borrar_datos,
    cancelar,
    mover,
    reservar,
)
from apps.clinica.models import Especialista, Tratamiento
from tests.conftest import Pedir

Hora = Callable[..., datetime]


def test_la_misma_hora_no_se_da_dos_veces(pedir: Pedir) -> None:
    reservar(pedir())
    with pytest.raises(HoraOcupada):
        reservar(pedir())
    assert Cita.objects.count() == 1


def test_basta_con_que_se_crucen_un_rato(pedir: Pedir, a_las: Hora) -> None:
    reservar(pedir())
    with pytest.raises(HoraOcupada):
        reservar(pedir(inicio=a_las(9)))


def test_el_mismo_envio_crea_una_sola_cita(pedir: Pedir) -> None:
    pedido = pedir()
    assert reservar(pedido) == reservar(pedido)
    assert Cita.objects.count() == 1


def test_sin_especialista_se_reparte_el_trabajo(pedir: Pedir, a_las: Hora) -> None:
    primera = reservar(pedir(especialista=None, inicio=a_las(9)))
    segunda = reservar(pedir(especialista=None, inicio=a_las(9)))
    assert primera.especialista != segunda.especialista
    with pytest.raises(HoraOcupada):
        reservar(pedir(especialista=None, inicio=a_las(9)))


@pytest.mark.parametrize(("hora", "minuto"), [(7, 0), (10, 7), (23, 0)])
def test_no_se_inventan_horas(pedir: Pedir, a_las: Hora, hora: int, minuto: int) -> None:
    with pytest.raises(HoraOcupada):
        reservar(pedir(inicio=a_las(hora, minuto)))


def test_quien_no_hace_ese_tratamiento_no_lo_atiende(pedir: Pedir) -> None:
    clara = Especialista.objects.get(slug="clara-benavides")
    with pytest.raises(HoraOcupada):
        reservar(pedir(especialista=clara))


def test_la_base_de_datos_rechaza_una_casilla_repetida(pedir: Pedir) -> None:
    casilla = reservar(pedir()).casillas.first()
    assert casilla
    with pytest.raises(IntegrityError), transaction.atomic():
        Casilla.objects.create(
            especialista=casilla.especialista, inicio=casilla.inicio, cita=casilla.cita
        )


def test_confirma_por_correo_con_el_enlace(
    pedir: Pedir, django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        cita = reservar(pedir())
    (correo,) = mail.outbox
    assert correo.to == ["ana@example.com"]
    assert cita.codigo in correo.subject
    assert cita.get_absolute_url() in correo.body
    assert "$480" in correo.body


def test_mover_libera_la_hora_vieja_y_conserva_el_precio(pedir: Pedir, a_las: Hora) -> None:
    cita = reservar(pedir())
    mover(cita, a_las(8))
    cita.refresh_from_db()
    assert (cita.inicio, cita.fin) == (a_las(8), a_las(9, 30))
    assert cita.casillas.count() == 7
    reservar(pedir())  # las 10:00 quedaron libres


def test_mover_media_hora_no_choca_consigo_misma(pedir: Pedir, a_las: Hora) -> None:
    cita = reservar(pedir())
    mover(cita, a_las(9, 30))
    assert cita.inicio == a_las(9, 30)


def test_si_no_se_puede_mover_queda_como_estaba(pedir: Pedir, a_las: Hora) -> None:
    ocupada, cita = reservar(pedir(inicio=a_las(8))), reservar(pedir())
    with pytest.raises(HoraOcupada):
        mover(cita, ocupada.inicio)
    assert cita.inicio == a_las(10)
    assert cita.casillas.count() == 7


def test_al_cancelar_la_hora_vuelve_a_estar_libre(pedir: Pedir) -> None:
    cita = reservar(pedir())
    cancelar(cita)
    cancelar(cita)  # repetirlo no molesta
    assert not cita.casillas.exists()
    assert reservar(pedir())


def test_a_menos_de_un_dia_no_se_cambia_en_linea(pedir: Pedir, a_las: Hora) -> None:
    cita = reservar(pedir())
    pronto = timezone.now() + timedelta(hours=23)
    Cita.objects.filter(pk=cita.pk).update(inicio=pronto, fin=pronto + timedelta(hours=1))
    cita.refresh_from_db()
    with pytest.raises(FueraDePlazo):
        mover(cita, a_las(8))
    with pytest.raises(FueraDePlazo):
        cancelar(cita)
    assert cancelar(cita, desde_panel=True).estado == Cita.Estado.CANCELADA


def test_borrar_los_datos_conserva_la_cuenta(pedir: Pedir) -> None:
    cita = reservar(pedir(nota="Alergia al látex"))
    borrar_datos(cita)
    cita.refresh_from_db()
    assert "Ana" not in cita.nombre
    assert not cita.nota
    assert not cita.telefono
    assert cita.total == 480


@pytest.mark.django_db(transaction=True)
def test_dos_personas_a_la_vez_y_una_sola_cita(a_las: Hora) -> None:
    """Las dos leen la hora como libre antes de que ninguna escriba."""
    call_command("poblar", verbosity=0)
    salida = Barrier(2, timeout=10)
    original = servicios._candidatos
    corona = Tratamiento.objects.get(slug="corona")
    irene = Especialista.objects.get(slug="irene-solorzano")

    def juntos(pedido: Solicitud) -> list[int]:
        libres = original(pedido)
        salida.wait()
        return libres

    def intentar(n: int) -> bool:
        pedido = Solicitud(
            corona, a_las(10), f"P{n}", f"p{n}@example.com", "8888 0000", uuid4(), irene
        )
        try:
            reservar(pedido)
        except HoraOcupada:
            return False
        finally:
            connection.close()
        return True

    with patch.object(servicios, "_candidatos", juntos), ThreadPoolExecutor(2) as hilos:
        logros = list(hilos.map(intentar, range(2)))
    assert sorted(logros) == [False, True]
    assert Cita.objects.count() == 1
