"""Cuánto cuesta una cita. Lo decide siempre el servidor; el navegador solo lo muestra."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from apps.citas.models import Cupon, Temporada
from apps.clinica.models import Tratamiento

CENTAVO = Decimal("0.01")


class CuponInvalido(Exception):
    """El cupón no aplica. El mensaje explica por qué y se muestra tal cual."""


@dataclass(frozen=True, slots=True)
class Cotizacion:
    base: Decimal
    temporada: str
    ajuste: Decimal
    cupon: Cupon | None
    descuento: Decimal
    total: Decimal


def redondear(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, ROUND_HALF_UP)


def temporada_en(fecha: date) -> Temporada | None:
    return Temporada.objects.filter(desde__lte=fecha, hasta__gte=fecha).first()


def buscar_cupon(codigo: str, tratamiento: Tratamiento, monto: Decimal, hoy: date) -> Cupon:
    cupon = Cupon.objects.filter(codigo=codigo.strip().upper(), activo=True).first()
    if cupon is None:
        raise CuponInvalido("Ese código no existe. Revisa que esté bien escrito.")
    if hoy < cupon.desde:
        raise CuponInvalido(f"El cupón vale desde el {cupon.desde:%d/%m/%Y}.")
    if hoy > cupon.hasta:
        raise CuponInvalido(f"El cupón venció el {cupon.hasta:%d/%m/%Y}.")
    if monto < cupon.minimo:
        raise CuponInvalido(f"El cupón pide un mínimo de ${cupon.minimo:.0f}.")
    validos = {t.pk for t in cupon.tratamientos.all()}
    if validos and tratamiento.pk not in validos:
        raise CuponInvalido(f"El cupón no aplica a {tratamiento.nombre.lower()}.")
    if cupon.usos >= cupon.usos_maximos:
        raise CuponInvalido("El cupón ya se usó todas las veces posibles.")
    return cupon


def cotizar(tratamiento: Tratamiento, fecha: date, hoy: date, codigo: str = "") -> Cotizacion:
    base = tratamiento.precio
    temporada = temporada_en(fecha)
    con_temporada = redondear(base * temporada.factor) if temporada else base
    cupon, descuento = None, Decimal(0)
    if codigo.strip():
        cupon = buscar_cupon(codigo, tratamiento, con_temporada, hoy)
        es_porcentaje = cupon.tipo == Cupon.Tipo.PORCENTAJE
        bruto = con_temporada * cupon.valor / 100 if es_porcentaje else cupon.valor
        descuento = min(con_temporada, redondear(bruto))
    return Cotizacion(
        base=base,
        temporada=temporada.nombre if temporada else "",
        ajuste=con_temporada - base,
        cupon=cupon,
        descuento=descuento,
        total=con_temporada - descuento,
    )
