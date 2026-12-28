"""Anticipos con Stripe, sin llamar a Stripe."""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import time
from typing import Any
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import parse_qs

import pytest
from django.test import Client
from pytest_django import Settings

from apps.citas import pagos
from apps.citas.models import Cita
from apps.citas.servicios import reservar
from tests.conftest import Pedir

SECRETO = "whsec_prueba"


@pytest.fixture
def cita(pedir: Pedir, settings: Settings) -> Cita:
    settings.STRIPE_SECRET_KEY = "sk_test_prueba"
    settings.STRIPE_WEBHOOK_SECRET = SECRETO
    return reservar(pedir())


def aviso(cita: Cita, **cambios: Any) -> bytes:
    sesion = {
        "id": "cs_1",
        "client_reference_id": str(cita.clave),
        "payment_status": "paid",
        "amount_total": 9600,
    }
    datos = {"type": "checkout.session.completed", "data": {"object": {**sesion, **cambios}}}
    return json.dumps(datos).encode()


def mandar(client: Client, cuerpo: bytes, secreto: str = SECRETO, hace: int = 0) -> int:
    momento = str(int(time.time()) - hace)
    firma = hmac.new(secreto.encode(), f"{momento}.".encode() + cuerpo, hashlib.sha256).hexdigest()
    return client.post(
        "/pagos/aviso/",
        cuerpo,
        content_type="application/json",
        headers={"Stripe-Signature": f"t={momento},v1={firma}"},
    ).status_code


def test_un_aviso_repetido_suma_una_vez(client: Client, cita: Cita) -> None:
    assert mandar(client, aviso(cita)) == 200
    assert mandar(client, aviso(cita)) == 200
    cita.refresh_from_db()
    assert cita.pagado == 96
    assert cita.saldo == 384


def test_firma_falsa_o_vieja(client: Client, cita: Cita) -> None:
    assert mandar(client, aviso(cita), secreto="otro") == 400
    assert mandar(client, aviso(cita), hace=600) == 400
    assert client.post("/pagos/aviso/", b"{}", content_type="application/json").status_code == 400
    cita.refresh_from_db()
    assert not cita.pagado


def test_sin_cobrar_no_se_anota(client: Client, cita: Cita) -> None:
    mandar(client, aviso(cita, payment_status="unpaid"))
    cita.refresh_from_db()
    assert not cita.pagado


def test_abre_el_pago_por_el_anticipo(client: Client, cita: Cita) -> None:
    respuesta = io.BytesIO(b'{"url": "https://checkout.stripe.com/c/pay/1"}')
    with patch.object(pagos, "urlopen", return_value=respuesta) as llamada:
        destino = client.post(f"{cita.get_absolute_url()}pagar/")["Location"]
    assert destino == "https://checkout.stripe.com/c/pay/1"
    enviado = parse_qs(llamada.call_args.args[0].data.decode())
    assert enviado["line_items[0][price_data][unit_amount]"] == ["9600"]


def test_si_stripe_no_contesta_la_cita_sigue(client: Client, cita: Cita) -> None:
    with patch.object(pagos, "urlopen", side_effect=URLError("caído")):
        respuesta = client.post(f"{cita.get_absolute_url()}pagar/", follow=True)
    assert "Tu cita sigue en pie" in respuesta.content.decode()


def test_sin_claves_no_hay_cobro(client: Client, pedir: Pedir) -> None:
    cita = reservar(pedir())
    assert "pagar/" not in client.get(cita.get_absolute_url()).content.decode()
    assert client.post("/pagos/aviso/", b"{}", content_type="application/json").status_code == 404
