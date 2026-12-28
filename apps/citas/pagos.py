"""Anticipo con Stripe Checkout. La tarjeta se escribe en la página de Stripe, nunca aquí.

Sin `STRIPE_SECRET_KEY` el cobro en línea no aparece y la cita se paga en la clínica.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.db import transaction

from apps.citas.models import Cita

SESIONES = "https://api.stripe.com/v1/checkout/sessions"
TOLERANCIA = 300  # segundos


class FirmaInvalida(Exception):
    pass


def activos() -> bool:
    return bool(settings.STRIPE_SECRET_KEY and settings.STRIPE_WEBHOOK_SECRET)


def abrir_pago(cita: Cita) -> str:
    """Crea la sesión de pago y devuelve la dirección a la que se envía a la persona."""
    enlace = f"{settings.SITE_URL}{cita.get_absolute_url()}"
    datos = {
        "mode": "payment",
        "client_reference_id": str(cita.clave),
        "customer_email": cita.correo,
        "success_url": f"{enlace}?pago=recibido",
        "cancel_url": enlace,
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": settings.REGLAS.moneda.lower(),
        "line_items[0][price_data][unit_amount]": str(int(cita.anticipo * 100)),
        "line_items[0][price_data][product_data][name]": f"Anticipo de tu cita {cita.codigo}",
    }
    llave = base64.b64encode(f"{settings.STRIPE_SECRET_KEY}:".encode()).decode()
    pedido = Request(
        SESIONES,
        data=urlencode(datos).encode(),
        headers={
            "Authorization": f"Basic {llave}",
            # Pulsar dos veces abre la misma sesión en lugar de cobrar dos veces.
            "Idempotency-Key": f"anticipo-{cita.clave}-{cita.anticipo}",
        },
    )
    with urlopen(pedido, timeout=10) as respuesta:  # noqa: S310
        return str(json.load(respuesta)["url"])


def leer_aviso(cuerpo: bytes, firma: str) -> dict[str, Any]:
    """Comprueba que el aviso viene de Stripe y que no es una copia vieja."""
    partes = [p.split("=", 1) for p in firma.split(",") if "=" in p]
    momento = next((v for k, v in partes if k == "t"), "")
    if not momento.isdigit() or abs(time.time() - int(momento)) > TOLERANCIA:
        raise FirmaInvalida
    secreto = settings.STRIPE_WEBHOOK_SECRET.encode()
    esperada = hmac.new(secreto, f"{momento}.".encode() + cuerpo, hashlib.sha256).hexdigest()
    if not any(k == "v1" and hmac.compare_digest(v, esperada) for k, v in partes):
        raise FirmaInvalida
    aviso: dict[str, Any] = json.loads(cuerpo)
    return aviso


@transaction.atomic
def registrar(aviso: dict[str, Any]) -> None:
    sesion = aviso.get("data", {}).get("object", {})
    if aviso.get("type") != "checkout.session.completed" or sesion.get("payment_status") != "paid":
        return
    clave = sesion.get("client_reference_id")
    cita = Cita.objects.select_for_update().filter(clave=clave).first() if clave else None
    # Stripe puede repetir un aviso: la referencia evita sumarlo dos veces.
    if cita is None or cita.pago_referencia == sesion["id"]:
        return
    cita.pagado += Decimal(sesion["amount_total"]) / 100
    cita.pago_referencia = sesion["id"]
    cita.save(update_fields=["pagado", "pago_referencia", "cambiada"])
