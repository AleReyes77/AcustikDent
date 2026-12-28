"""Registro, entrada y la página de cada paciente."""

from __future__ import annotations

from typing import cast

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from apps.citas.limites import limitar
from apps.citas.models import Cita
from apps.citas.servicios import borrar_datos
from apps.cuentas.formularios import DatosForm, RegistroForm
from apps.cuentas.models import Persona


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@limitar("registro", limit=8, seconds=600)
def registro(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("cuentas:inicio")
    formulario = RegistroForm(request.POST or None)
    if request.method == "POST" and formulario.is_valid():
        login(request, formulario.save())
        messages.success(request, "Tu cuenta está lista.")
        return redirect("cuentas:inicio")
    return render(request, "cuentas/registro.html", {"form": formulario})


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def inicio(request: HttpRequest) -> HttpResponse:
    persona = cast(Persona, request.user)
    formulario = DatosForm(request.POST or None, instance=persona)
    if request.method == "POST" and formulario.is_valid():
        formulario.save()
        messages.success(request, "Tus datos quedaron guardados.")
        return redirect("cuentas:inicio")
    # Solo las citas hechas con la sesión abierta. Buscar por correo mostraría citas ajenas a
    # quien se registre con un correo que no es suyo.
    citas = persona.citas.select_related("tratamiento", "especialista").order_by("inicio")
    ahora = timezone.now()
    contexto = {
        "form": formulario,
        "proximas": citas.filter(inicio__gte=ahora, estado=Cita.Estado.CONFIRMADA),
        "pasadas": citas.exclude(inicio__gte=ahora, estado=Cita.Estado.CONFIRMADA).reverse()[:20],
    }
    return render(request, "cuentas/inicio.html", contexto)


@login_required
@require_POST
def borrar(request: HttpRequest) -> HttpResponse:
    persona = cast(Persona, request.user)
    if persona.is_staff:
        messages.error(request, "Las cuentas del equipo se cierran desde el panel.")
        return redirect("cuentas:inicio")
    if persona.citas.filter(inicio__gte=timezone.now(), estado=Cita.Estado.CONFIRMADA).exists():
        messages.error(request, "Tienes una cita pendiente. Cancélala y vuelve a intentarlo.")
        return redirect("cuentas:inicio")
    for cita in persona.citas.all():
        borrar_datos(cita)
    logout(request)
    persona.delete()
    messages.success(request, "Borramos tu cuenta y tus datos.")
    return redirect("clinica:inicio")
