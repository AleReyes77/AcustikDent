"""Registro, entrada, recuperación y borrado de la cuenta."""

from __future__ import annotations

import re

import pytest
from django.core import mail
from django.test import Client

from apps.citas.models import Cita
from apps.citas.servicios import cancelar, reservar
from apps.cuentas.models import Persona
from tests.conftest import Datos, Pedir

CLAVE = "una-clave-larga-88"
REGISTRO = {"nombre": "Ana Prueba", "email": "Ana@Example.com", "telefono": "8888 0000",
            "password1": CLAVE, "password2": CLAVE}  # fmt: skip


@pytest.fixture
def ana(clinica: None) -> Persona:
    return Persona.objects.create_user("ana@example.com", CLAVE, nombre="Ana Prueba")


def test_registro_y_entrada(client: Client, db: None) -> None:
    assert client.post("/cuenta/registro/", REGISTRO)["Location"] == "/cuenta/"
    persona = Persona.objects.get()
    assert persona.email == "ana@example.com"
    assert not persona.is_staff
    client.post("/cuenta/salir/")
    entrada = {"username": "ANA@example.com", "password": CLAVE}
    assert client.post("/cuenta/entrar/", entrada)["Location"] == "/cuenta/"


def test_nadie_se_registra_como_personal(client: Client, db: None) -> None:
    client.post("/cuenta/registro/", {**REGISTRO, "is_staff": "1", "is_superuser": "1"})
    persona = Persona.objects.get()
    assert not (persona.is_staff or persona.is_superuser)


def test_correo_repetido_y_clave_debil(client: Client, ana: Persona) -> None:
    html = client.post("/cuenta/registro/", {**REGISTRO, "password1": "1234", "password2": "1234"})
    texto = html.content.decode()
    assert "Ya hay una cuenta" in texto
    assert Persona.objects.count() == 1


def test_se_frena_a_quien_prueba_claves(client: Client, ana: Persona) -> None:
    datos = {"username": ana.email, "password": "mala"}
    for _ in range(10):
        assert client.post("/cuenta/entrar/", datos).status_code == 200
    assert client.post("/cuenta/entrar/", datos).status_code == 429
    assert Client().post("/admin/login/", datos).status_code == 200


def test_solo_se_ven_las_citas_propias(
    client: Client, ana: Persona, datos: Datos, pedir: Pedir
) -> None:
    # Alguien reservó sin cuenta con el mismo correo: no se muestra, podría ser de otra persona.
    ajena = reservar(pedir())
    client.force_login(ana)
    client.post("/reservar/", datos(especialista="julian-mairena"))
    propia = Cita.objects.get(persona=ana)
    html = client.get("/cuenta/").content.decode()
    assert str(propia.clave) in html
    assert str(ajena.clave) not in html


def test_la_cuenta_pide_entrar(client: Client, db: None) -> None:
    assert client.get("/cuenta/")["Location"].startswith("/cuenta/entrar/")


def test_no_se_borra_la_cuenta_con_una_cita_pendiente(
    client: Client, ana: Persona, pedir: Pedir
) -> None:
    cita = reservar(pedir(persona=ana))
    client.force_login(ana)
    client.post("/cuenta/borrar/")
    assert Persona.objects.filter(pk=ana.pk).exists()
    cancelar(cita)
    client.post("/cuenta/borrar/")
    assert not Persona.objects.exists()
    cita.refresh_from_db()
    assert cita.persona is None
    assert "ana" not in cita.correo


def test_recuperar_la_clave(client: Client, ana: Persona) -> None:
    client.post("/cuenta/recuperar/", {"email": ana.email})
    (correo,) = mail.outbox
    enlace = re.search(r"/cuenta/clave/\S+", str(correo.body))
    assert enlace
    pagina = client.get(enlace[0], follow=True)
    nueva = {"new_password1": "otra-clave-larga-77", "new_password2": "otra-clave-larga-77"}
    client.post(pagina.redirect_chain[-1][0], nueva)
    ana.refresh_from_db()
    assert ana.check_password("otra-clave-larga-77")


def test_recuperar_no_dice_si_el_correo_existe(client: Client, db: None) -> None:
    respuesta = client.post("/cuenta/recuperar/", {"email": "nadie@example.com"})
    assert respuesta["Location"] == "/cuenta/recuperar/enviado/"
    assert not mail.outbox
