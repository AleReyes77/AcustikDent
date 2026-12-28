"""Temporadas y cupones. El precio lo decide el servidor."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.citas.models import Cupon, Temporada
from apps.citas.precios import CuponInvalido, cotizar
from apps.citas.servicios import cancelar, reservar
from apps.clinica.models import Tratamiento
from tests.conftest import Pedir


def cupon(**cambios: Any) -> Cupon:
    hoy = timezone.localdate()
    datos: dict[str, Any] = {
        "codigo": "calma",
        "descripcion": "Prueba",
        "valor": Decimal(10),
        "desde": hoy,
        "hasta": hoy + timedelta(days=60),
    }
    return Cupon.objects.create(**{**datos, **cambios})


def test_sin_nada_vale_su_precio(corona: Tratamiento, lunes: date) -> None:
    precio = cotizar(corona, lunes, timezone.localdate())
    assert precio.total == precio.base == corona.precio
    assert not precio.ajuste
    assert not precio.descuento


def test_la_temporada_va_antes_que_el_cupon(corona: Tratamiento, lunes: date) -> None:
    corona.precio = Decimal("99.99")
    Temporada.objects.create(nombre="Baja", desde=lunes, hasta=lunes, factor=Decimal("0.90"))
    cupon()
    precio = cotizar(corona, lunes, timezone.localdate(), " calma ")
    assert precio.ajuste == Decimal("-10.00")  # 99.99 baja a 89.99
    assert precio.descuento == Decimal("9.00")
    assert precio.total == Decimal("80.99")
    assert precio.total == precio.base + precio.ajuste - precio.descuento


def test_la_temporada_no_sale_de_sus_fechas(corona: Tratamiento, lunes: date) -> None:
    Temporada.objects.create(nombre="Baja", desde=lunes, hasta=lunes, factor=Decimal("0.50"))
    assert cotizar(corona, lunes + timedelta(days=1), lunes).total == corona.precio


def test_dos_temporadas_no_se_cruzan(db: None, lunes: date) -> None:
    Temporada.objects.create(nombre="Una", desde=lunes, hasta=lunes, factor=Decimal(1))
    otra = Temporada(nombre="Otra", desde=lunes, hasta=lunes, factor=Decimal(1))
    with pytest.raises(ValidationError, match="Se cruza"):
        otra.full_clean()


def test_un_monto_mayor_que_el_precio_deja_en_cero(corona: Tratamiento, lunes: date) -> None:
    cupon(tipo=Cupon.Tipo.MONTO, valor=Decimal(9000))
    assert cotizar(corona, lunes, timezone.localdate(), "CALMA").total == 0


@pytest.mark.parametrize(
    ("cambios", "aviso"),
    [
        ({"activo": False}, "no existe"),
        ({"desde": timezone.localdate() + timedelta(days=5)}, "vale desde"),
        ({"hasta": timezone.localdate() - timedelta(days=1)}, "venció"),
        ({"minimo": Decimal(5000)}, "mínimo"),
        ({"usos_maximos": 0}, "ya se usó"),
    ],
)
def test_cada_cupon_que_no_vale_dice_por_que(
    corona: Tratamiento, lunes: date, cambios: dict[str, Any], aviso: str
) -> None:
    cupon(**cambios)
    with pytest.raises(CuponInvalido, match=aviso):
        cotizar(corona, lunes, timezone.localdate(), "CALMA")


def test_un_cupon_puede_ser_de_un_solo_tratamiento(corona: Tratamiento, lunes: date) -> None:
    cupon().tratamientos.set([Tratamiento.objects.get(slug="limpieza")])
    with pytest.raises(CuponInvalido, match="no aplica a corona"):
        cotizar(corona, lunes, timezone.localdate(), "CALMA")


def test_al_cancelar_se_recupera_el_uso(pedir: Pedir) -> None:
    vale = cupon(usos_maximos=1)
    cita = reservar(pedir(cupon="calma"))
    assert cita.descuento == Decimal("48.00")
    assert vale.usos == 1
    with pytest.raises(CuponInvalido):
        cotizar(cita.tratamiento, timezone.localdate(), timezone.localdate(), "CALMA")
    cancelar(cita)
    assert vale.usos == 0


def test_cambiar_un_precio_no_toca_las_citas_hechas(pedir: Pedir, corona: Tratamiento) -> None:
    cita = reservar(pedir())
    Tratamiento.objects.filter(pk=corona.pk).update(precio=Decimal(1))
    cita.refresh_from_db()
    assert cita.total == Decimal(480)
