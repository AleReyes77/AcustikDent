"""Páginas y API de la agenda."""

from __future__ import annotations

import calendar
import logging
import re
import uuid
from datetime import UTC, date, datetime
from typing import Any
from urllib.error import URLError

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from apps.citas import pagos
from apps.citas.agenda import cupos_por_dia, horas_del_dia, proxima_hora
from apps.citas.formularios import BuscarForm, CitaForm, ConsultaForm, MomentoField
from apps.citas.limites import limitar
from apps.citas.models import Cita
from apps.citas.precios import Cotizacion, CuponInvalido, cotizar
from apps.citas.servicios import FueraDePlazo, HoraOcupada, cancelar, mover, reservar
from apps.clinica.models import Especialista, Tratamiento
from apps.cuentas.models import Persona

log = logging.getLogger(__name__)


def _fecha(texto: str) -> date | None:
    try:
        return date.fromisoformat(texto)
    except ValueError:
        return None


def _error(errores: dict[str, Any], estado: int = 400) -> JsonResponse:
    return JsonResponse({"errores": errores}, status=estado)


def _precio(c: Cotizacion) -> dict[str, Any]:
    return {
        "base": float(c.base),
        "temporada": c.temporada,
        "ajuste": float(c.ajuste),
        "cupon": c.cupon.codigo if c.cupon else "",
        "descuento": float(c.descuento),
        "total": float(c.total),
    }


# --- API ---------------------------------------------------------------------------------------


@require_safe
@never_cache
def api_calendario(request: HttpRequest) -> JsonResponse:
    consulta = ConsultaForm(request.GET)
    mes = re.fullmatch(r"(\d{4})-(0[1-9]|1[0-2])", request.GET.get("mes", ""))
    if not consulta.is_valid() or not mes:
        return _error({**consulta.errors, **({} if mes else {"mes": ["Falta el mes."]})})
    anio, numero = int(mes[1]), int(mes[2])
    if not date.min.year < anio < date.max.year:
        return _error({"mes": ["Ese año no existe en la agenda."]})
    datos = consulta.cleaned_data
    dias = cupos_por_dia(
        datos["tratamiento"],
        datos["especialista"],
        date(anio, numero, 1),
        date(anio, numero, calendar.monthrange(anio, numero)[1]),
    )
    return JsonResponse({"dias": {dia.isoformat(): libres for dia, libres in dias.items()}})


@require_safe
@never_cache
def api_horas(request: HttpRequest) -> JsonResponse:
    consulta, dia = ConsultaForm(request.GET), _fecha(request.GET.get("fecha", ""))
    if not consulta.is_valid() or dia is None:
        return _error({**consulta.errors, **({} if dia else {"fecha": ["Falta el día."]})})
    datos = consulta.cleaned_data
    horas = horas_del_dia(datos["tratamiento"], datos["especialista"], dia)
    nombres = dict(Especialista.objects.values_list("pk", "nombre"))
    return JsonResponse(
        {
            "horas": [
                {
                    "inicio": timezone.localtime(hora).isoformat(),
                    "hora": f"{timezone.localtime(hora):%H:%M}",
                    "con": [nombres[pk] for pk in quienes],
                }
                for hora, quienes in horas.items()
            ],
            "precio": _precio(cotizar(datos["tratamiento"], dia, timezone.localdate())),
        }
    )


@require_safe
@never_cache
@limitar("cotizar", limit=60, seconds=60, method="GET")
def api_cotizar(request: HttpRequest) -> JsonResponse:
    """Con límite de intentos: así nadie adivina cupones probando códigos."""
    consulta, dia = ConsultaForm(request.GET), _fecha(request.GET.get("fecha", ""))
    if not consulta.is_valid():
        return _error(dict(consulta.errors))
    hoy = timezone.localdate()
    try:
        precio = cotizar(
            consulta.cleaned_data["tratamiento"], dia or hoy, hoy, request.GET.get("cupon", "")[:20]
        )
    except CuponInvalido as error:
        return _error({"cupon": [str(error)]})
    return JsonResponse(_precio(precio))


@require_safe
@never_cache
def api_proximas(request: HttpRequest) -> JsonResponse:
    """La próxima hora libre de cada tratamiento, para la portada y la galería."""
    proximas = {}
    for tratamiento in Tratamiento.objects.filter(visible=True):
        hora = proxima_hora(tratamiento)
        proximas[tratamiento.slug] = timezone.localtime(hora).isoformat() if hora else None
    return JsonResponse({"proximas": proximas})


# --- Reservar ----------------------------------------------------------------------------------


def _persona(request: HttpRequest) -> Persona | None:
    return request.user if isinstance(request.user, Persona) else None


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@limitar("reservar", limit=12, seconds=600)
def reservar_vista(request: HttpRequest) -> HttpResponse:
    quiere_json = request.headers.get("Accept", "").startswith("application/json")
    persona = _persona(request)
    if request.method == "POST":
        formulario = CitaForm(request.POST)
        estado = 400
        if formulario.is_valid():
            try:
                cita = reservar(formulario.solicitud(persona))
            except HoraOcupada as error:
                formulario.add_error("inicio", str(error))
                estado = 409
            except CuponInvalido as error:
                formulario.add_error("cupon", str(error))
            else:
                enlace = f"{cita.get_absolute_url()}?nueva=1"
                return JsonResponse({"enlace": enlace}) if quiere_json else redirect(enlace)
        if quiere_json:
            return _error(dict(formulario.errors), estado)
    else:
        datos = (
            {"nombre": persona.nombre, "correo": persona.email, "telefono": persona.telefono}
            if persona
            else {}
        )
        formulario = CitaForm(initial=datos)
        estado = 200
    return render(
        request, "citas/reservar.html", _para_reservar(request, formulario), status=estado
    )


def _para_reservar(request: HttpRequest, formulario: CitaForm) -> dict[str, Any]:
    """Sin JavaScript, el día y el tratamiento llegan en la dirección y las horas ya van puestas."""
    datos = request.POST or request.GET
    consulta, horas = ConsultaForm(datos), {}
    dia = _fecha(datos.get("fecha", "") or datos.get("inicio", "")[:10])
    if consulta.is_valid() and dia:
        limpio = consulta.cleaned_data
        horas = horas_del_dia(limpio["tratamiento"], limpio["especialista"], dia)
    return {
        "form": formulario,
        "envio": datos.get("envio") or uuid.uuid4(),
        "elegido": datos.get("tratamiento", ""),
        "con": datos.get("especialista", ""),
        "dia": dia,
        "horas": list(horas),
        "tratamientos": Tratamiento.objects.filter(visible=True),
        "especialistas": Especialista.objects.filter(visible=True).prefetch_related("tratamientos"),
    }


# --- La cita ya hecha --------------------------------------------------------------------------


def _cita(clave: uuid.UUID) -> Cita:
    return get_object_or_404(
        Cita.objects.select_related("tratamiento", "especialista"), clave=clave
    )


@never_cache
@require_safe
def detalle(request: HttpRequest, clave: uuid.UUID) -> HttpResponse:
    cita = _cita(clave)
    contexto = {
        "cita": cita,
        "nueva": "nueva" in request.GET,
        "puede_pagar": pagos.activos()
        and cita.estado == Cita.Estado.CONFIRMADA
        and not cita.pagado
        and cita.anticipo > 0,
    }
    return render(request, "citas/detalle.html", contexto)


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@limitar("cambiar", limit=12, seconds=600)
def cambiar(request: HttpRequest, clave: uuid.UUID) -> HttpResponse:
    cita = _cita(clave)
    if not cita.se_puede_cambiar:
        messages.error(request, str(FueraDePlazo()))
        return redirect(cita)
    if request.method == "POST":
        try:
            nuevo = MomentoField().clean(request.POST.get("inicio"))
            mover(cita, nuevo)
        except (HoraOcupada, FueraDePlazo) as error:
            messages.error(request, str(error))
        except ValidationError:
            messages.error(request, "Elige una de las horas libres.")
        else:
            messages.success(request, "Listo: tu cita tiene hora nueva.")
            return redirect(cita)
    dia = _fecha(request.GET.get("fecha", "")) or timezone.localdate(cita.inicio)
    horas = list(horas_del_dia(cita.tratamiento, cita.especialista, dia))
    return render(request, "citas/cambiar.html", {"cita": cita, "dia": dia, "horas": horas})


@require_POST
@limitar("cancelar", limit=12, seconds=600)
def cancelar_vista(request: HttpRequest, clave: uuid.UUID) -> HttpResponse:
    cita = _cita(clave)
    try:
        cancelar(cita)
    except FueraDePlazo as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "Tu cita quedó cancelada y la hora está libre otra vez.")
    return redirect(cita)


@require_safe
def calendario_ics(request: HttpRequest, clave: uuid.UUID) -> HttpResponse:
    cita = _cita(clave)
    texto = render_to_string(
        "citas/cita.ics",
        {
            "cita": cita,
            "inicio": f"{cita.inicio.astimezone(UTC):%Y%m%dT%H%M%SZ}",
            "fin": f"{cita.fin.astimezone(UTC):%Y%m%dT%H%M%SZ}",
            "ahora": f"{datetime.now(UTC):%Y%m%dT%H%M%SZ}",
            "sitio": settings.SITE_URL,
        },
    )
    respuesta = HttpResponse(
        "\r\n".join(texto.strip().splitlines()) + "\r\n",
        content_type="text/calendar; charset=utf-8",
    )
    respuesta["Content-Disposition"] = f'attachment; filename="acustikdent-{cita.codigo}.ics"'
    return respuesta


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@limitar("buscar", limit=10, seconds=600)
def buscar(request: HttpRequest) -> HttpResponse:
    formulario = BuscarForm(request.POST or None)
    if request.method == "POST" and formulario.is_valid():
        if cita := formulario.buscar():
            return redirect(cita)
        formulario.add_error(None, "No hay una cita con ese código y ese correo.")
    return render(request, "citas/buscar.html", {"form": formulario})


# --- Pagos -------------------------------------------------------------------------------------


@require_POST
@limitar("pagar", limit=10, seconds=600)
def pagar(request: HttpRequest, clave: uuid.UUID) -> HttpResponse:
    cita = _cita(clave)
    if not pagos.activos() or cita.estado != Cita.Estado.CONFIRMADA or cita.pagado:
        return redirect(cita)
    try:
        return redirect(pagos.abrir_pago(cita))
    except URLError, TimeoutError, KeyError, ValueError:
        log.exception("No se pudo abrir el pago de %s", cita.codigo)
        messages.error(request, "El pago no abrió. Tu cita sigue en pie; prueba en unos minutos.")
        return redirect(cita)


@csrf_exempt  # Stripe no tiene nuestra cookie: lo que cuenta es la firma del aviso.
@require_POST
def aviso_de_pago(request: HttpRequest) -> HttpResponse:
    if not pagos.activos():
        return HttpResponse(status=404)
    try:
        aviso = pagos.leer_aviso(request.body, request.headers.get("Stripe-Signature", ""))
    except pagos.FirmaInvalida, ValueError:
        return HttpResponse(status=400)
    pagos.registrar(aviso)
    return HttpResponse(status=200)
