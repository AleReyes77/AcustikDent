"""El panel: permisos, altas por teléfono, fotos y exportación."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from io import BytesIO

import pytest
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from PIL import Image

from apps.citas.models import Cierre, Cita
from apps.citas.servicios import reservar
from apps.clinica.models import Especialista, Medio, Tratamiento
from apps.cuentas.models import Persona
from tests.conftest import Pedir

Hora = Callable[..., datetime]


@pytest.fixture
def recepcion(client: Client, clinica: None) -> Client:
    persona = Persona.objects.create_user("rec@example.com", "x", nombre="Rec", is_staff=True)
    persona.groups.add(Group.objects.get(name="Recepción"))
    client.force_login(persona)
    return client


def accion(client: Client, nombre: str, *citas: Cita) -> str:
    datos = {"action": nombre, "_selected_action": [cita.pk for cita in citas]}
    respuesta = client.post(reverse("admin:citas_cita_changelist"), datos, follow=True)
    return respuesta.content.decode("utf-8-sig")


def test_todas_las_listas_abren(admin_client: Client, pedir: Pedir) -> None:
    reservar(pedir())
    nombres = ["citas_cita", "citas_cierre", "citas_horario", "citas_temporada", "citas_cupon",
               "clinica_tratamiento", "clinica_especialista", "clinica_material", "clinica_medio",
               "clinica_comodidad", "clinica_opinion", "cuentas_persona"]  # fmt: skip
    for nombre in nombres:
        assert admin_client.get(reverse(f"admin:{nombre}_changelist")).status_code == 200
        assert admin_client.get(reverse(f"admin:{nombre}_add")).status_code == 200


def test_recepcion_no_cambia_precios_ni_cupones(recepcion: Client) -> None:
    assert recepcion.get(reverse("admin:citas_cita_changelist")).status_code == 200
    assert recepcion.get(reverse("admin:citas_cupon_changelist")).status_code == 403
    assert recepcion.get(reverse("admin:cuentas_persona_changelist")).status_code == 403
    corona = Tratamiento.objects.get(slug="corona")
    ficha = reverse("admin:clinica_tratamiento_change", args=[corona.pk])
    assert recepcion.post(ficha, {"precio": "1"}).status_code == 403


def test_el_publico_no_entra(client: Client, clinica: None) -> None:
    client.force_login(Persona.objects.create_user("p@example.com", "x", nombre="P"))
    for ruta in ("/admin/", reverse("admin:citas_agenda")):
        assert client.get(ruta)["Location"].startswith("/admin/login/")


def test_alta_por_telefono(recepcion: Client, a_las: Hora) -> None:
    datos = {
        "tratamiento": Tratamiento.objects.get(slug="corona").pk,
        "especialista": Especialista.objects.get(slug="irene-solorzano").pk,
        "inicio_0": f"{a_las(10):%d/%m/%Y}",
        "inicio_1": "10:00",
        "nombre": "Por teléfono",
        "correo": "tel@example.com",
        "telefono": "8888 0000",
    }
    alta = reverse("admin:citas_cita_add")
    assert recepcion.post(alta, datos).status_code == 302
    cita = Cita.objects.get()
    assert cita.total == 480
    assert cita.casillas.count() == 7
    # La segunda choca, igual que en la web.
    assert "no hay lugar" in recepcion.post(alta, datos).content.decode()


def test_la_agenda_del_dia(recepcion: Client, pedir: Pedir, a_las: Hora) -> None:
    cita = reservar(pedir())
    html = recepcion.get(reverse("admin:citas_agenda"), {"dia": f"{a_las(10):%Y-%m-%d}"})
    assert cita.nombre in html.content.decode()
    assert recepcion.get(reverse("admin:citas_agenda"), {"dia": "x"}).status_code == 200


def test_marcar_cancelar_y_borrar_datos(recepcion: Client, pedir: Pedir, a_las: Hora) -> None:
    una, otra = reservar(pedir()), reservar(pedir(inicio=a_las(8)))
    assert "1 citas pendientes no se tocaron" in accion(recepcion, "quitar_datos", una)
    accion(recepcion, "marcar_atendida", una)
    accion(recepcion, "cancelar_citas", otra)
    una.refresh_from_db()
    otra.refresh_from_db()
    assert (una.estado, otra.estado) == ("atendida", "cancelada")
    assert not otra.casillas.exists()


def test_excel_no_ejecuta_lo_que_escribe_un_paciente(recepcion: Client, pedir: Pedir) -> None:
    hoja = accion(recepcion, "descargar", reservar(pedir(nombre="=HYPERLINK(1)", nota="+1")))
    assert "'=HYPERLINK(1)" in hoja
    assert ",=HYPERLINK" not in hoja


def test_un_cierre_avisa_de_las_citas_ya_dadas(
    admin_client: Client, pedir: Pedir, a_las: Hora
) -> None:
    reservar(pedir())
    dia = f"{a_las(10):%d/%m/%Y}"
    datos = {"desde_0": dia, "desde_1": "08:00", "hasta_0": dia, "hasta_1": "18:00", "motivo": "F"}
    respuesta = admin_client.post(reverse("admin:citas_cierre_add"), datos, follow=True)
    assert "Hay 1 citas ya dadas" in respuesta.content.decode()
    assert Cierre.objects.count() == 1


def test_una_foto_subida_queda_en_webp_y_sin_ubicacion(clinica: None) -> None:
    foto, exif = Image.new("RGB", (3000, 2000), "#884422"), Image.Exif()
    exif[0x010F] = "Cámara secreta"
    crudo = BytesIO()
    foto.save(crudo, "JPEG", exif=exif)
    medio = Medio(titulo="Nueva", foto=SimpleUploadedFile("sala.jpg", crudo.getvalue()))
    medio.full_clean()
    medio.save()
    with Image.open(medio.foto) as guardada:
        assert guardada.format == "WEBP"
        assert guardada.size == (1920, 1280)
        assert not guardada.getexif()
    medio.foto.delete(save=False)


def test_un_video_falso_no_pasa(clinica: None) -> None:
    archivo = SimpleUploadedFile("malo.mp4", b"<script>alert(1)</script>")
    medio = Medio(titulo="Malo", base="sala", video_subido=archivo)
    with pytest.raises(Exception, match="no es un video MP4"):
        medio.full_clean()
