"""Datos que usan todas las páginas."""

from typing import Any

from django.conf import settings
from django.http import HttpRequest

CLINICA = {
    "nombre": "AcustikDent",
    "telefono": "+505 0000 0000",
    "telefono_enlace": "+50500000000",
    "correo": "hola@acustikdent.example",
    "zona": "Los Robles, Managua",
    "referencia": "A dos cuadras del parque, portón de latón",
    "lat": 12.1235,
    "lon": -86.2625,
    # Cambia cada dirección por la cuenta de la clínica.
    "redes": [
        ("Instagram", "https://www.instagram.com/"),
        ("Facebook", "https://www.facebook.com/"),
        ("WhatsApp", "https://wa.me/50500000000"),
    ],
}


def clinica(request: HttpRequest) -> dict[str, Any]:
    return {
        "clinica": CLINICA,
        "reglas": settings.REGLAS,
        "demo": settings.DEMO,
        "sitio": settings.SITE_URL,
    }
