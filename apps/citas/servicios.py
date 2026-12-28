"""Reservar, mover y cancelar. Cada operación se completa entera o no cambia nada."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial
from uuid import UUID

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.citas import correos
from apps.citas.agenda import casillas, horas_del_dia
from apps.citas.models import Casilla, Cita, Cupon
from apps.citas.precios import cotizar
from apps.clinica.models import Especialista, Tratamiento
from apps.cuentas.models import Persona


class HoraOcupada(Exception):
    def __init__(self) -> None:
        super().__init__("Esa hora se acaba de ocupar. Elige otra de las que siguen libres.")


class FueraDePlazo(Exception):
    def __init__(self) -> None:
        super().__init__("Esta cita ya no se puede cambiar en línea. Llámanos y lo resolvemos.")


@dataclass(frozen=True, slots=True)
class Solicitud:
    tratamiento: Tratamiento
    inicio: datetime
    nombre: str
    correo: str
    telefono: str
    envio: UUID
    especialista: Especialista | None = None
    nota: str = ""
    cupon: str = ""
    persona: Persona | None = None
    # En recepción se puede dar una hora sin el aviso mínimo.
    desde_panel: bool = False


def reservar(pedido: Solicitud) -> Cita:
    if repetida := Cita.objects.filter(envio=pedido.envio).first():
        return repetida
    for quien in _candidatos(pedido):
        try:
            with transaction.atomic():
                cita = _crear(pedido, quien)
                transaction.on_commit(partial(correos.confirmar.enqueue, cita.pk))
        except IntegrityError:
            # Puede ser el mismo envío, que llegó dos veces a la vez, o la hora recién ocupada.
            if repetida := Cita.objects.filter(envio=pedido.envio).first():
                return repetida
            continue
        return cita
    raise HoraOcupada


def _candidatos(pedido: Solicitud) -> list[int]:
    """Quiénes pueden atender a esa hora, primero quien tiene menos citas ese día."""
    dia = timezone.localdate(pedido.inicio)
    aviso = 0 if pedido.desde_panel else None
    horas = horas_del_dia(pedido.tratamiento, pedido.especialista, dia, aviso)
    libres = horas.get(pedido.inicio, [])
    citas = Cita.objects.filter(inicio__date=dia).exclude(estado=Cita.Estado.CANCELADA)
    carga = {quien: citas.filter(especialista=quien).count() for quien in libres}
    return sorted(libres, key=lambda quien: carga[quien])


def _crear(pedido: Solicitud, quien: int) -> Cita:
    hoy, dia = timezone.localdate(), timezone.localdate(pedido.inicio)
    if pedido.cupon:
        # Bloquea el cupón: dos personas no pueden gastar a la vez el último uso.
        list(Cupon.objects.select_for_update().filter(codigo=pedido.cupon.strip().upper()))
    precio = cotizar(pedido.tratamiento, dia, hoy, pedido.cupon)
    cita = Cita.objects.create(
        envio=pedido.envio,
        especialista_id=quien,
        tratamiento=pedido.tratamiento,
        persona=pedido.persona,
        inicio=pedido.inicio,
        fin=pedido.inicio + timedelta(minutes=pedido.tratamiento.duracion),
        nombre=pedido.nombre,
        correo=pedido.correo.lower(),
        telefono=pedido.telefono,
        nota=pedido.nota,
        base=precio.base,
        temporada=precio.temporada,
        ajuste=precio.ajuste,
        cupon=precio.cupon,
        descuento=precio.descuento,
        total=precio.total,
    )
    ocupar(cita)
    return cita


def ocupar(cita: Cita) -> None:
    minutos = round((cita.fin - cita.inicio).total_seconds() / 60)
    Casilla.objects.bulk_create(
        Casilla(especialista_id=cita.especialista_id, inicio=momento, cita=cita)
        for momento in casillas(cita.inicio, minutos)
    )


def mover(cita: Cita, inicio: datetime) -> Cita:
    """Cambia la hora con el mismo especialista y el mismo precio."""
    if not cita.se_puede_cambiar:
        raise FueraDePlazo
    try:
        with transaction.atomic():
            cita.casillas.all().delete()
            dia = timezone.localdate(inicio)
            if inicio not in horas_del_dia(cita.tratamiento, cita.especialista, dia):
                raise HoraOcupada
            cita.fin = inicio + (cita.fin - cita.inicio)
            cita.inicio = inicio
            cita.save(update_fields=["inicio", "fin", "cambiada"])
            ocupar(cita)
            transaction.on_commit(partial(correos.avisar_cambio.enqueue, cita.pk))
    except IntegrityError as error:
        cita.refresh_from_db()
        raise HoraOcupada from error
    except HoraOcupada:
        cita.refresh_from_db()
        raise
    return cita


def cancelar(cita: Cita, *, desde_panel: bool = False) -> Cita:
    if cita.estado == Cita.Estado.CANCELADA:
        return cita
    if not (desde_panel or cita.se_puede_cambiar):
        raise FueraDePlazo
    with transaction.atomic():
        cita.casillas.all().delete()
        cita.estado = Cita.Estado.CANCELADA
        cita.save(update_fields=["estado", "cambiada"])
        transaction.on_commit(partial(correos.avisar_cancelacion.enqueue, cita.pk))
    return cita


def borrar_datos(cita: Cita) -> None:
    """Quita lo personal y conserva fecha e importe, que la clínica necesita para sus cuentas."""
    cita.nombre, cita.correo, cita.telefono = "Datos borrados", "borrado@invalid", ""
    cita.nota, cita.persona = "", None
    cita.save(update_fields=["nombre", "correo", "telefono", "nota", "persona", "cambiada"])
