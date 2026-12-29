"""Cabeceras de seguridad que Django no pone por su cuenta."""

from collections.abc import Callable

from django.http import HttpRequest
from django.http.response import HttpResponseBase

Respuesta = Callable[[HttpRequest], HttpResponseBase]

PERMISOS = "camera=(), microphone=(), geolocation=(), payment=()"
# Ningún guion del sitio escribe HTML a mano, y así el navegador lo hace cumplir.
SIN_HTML_A_MANO = "; require-trusted-types-for 'script'; trusted-types 'none'"


def cabeceras(get_response: Respuesta) -> Respuesta:
    def middleware(request: HttpRequest) -> HttpResponseBase:
        respuesta = get_response(request)
        respuesta["Permissions-Policy"] = PERMISOS
        # Otra web no puede incrustar las fotos ni los videos de esta.
        respuesta["Cross-Origin-Resource-Policy"] = "same-origin"
        politica = respuesta.get("Content-Security-Policy")
        # El panel de Django sí escribe HTML: con esta regla dejaría de funcionar.
        if politica and not request.path.startswith("/admin/"):
            respuesta["Content-Security-Policy"] = politica + SIN_HTML_A_MANO
        return respuesta

    return middleware
