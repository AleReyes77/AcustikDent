"""Las páginas y la API, como las usa una persona."""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import CommandError, call_command
from django.test import Client, override_settings
from django.utils import timezone

from apps.citas.models import Cita, Cupon
from apps.citas.servicios import reservar
from apps.clinica.models import Tratamiento
from tests.conftest import Datos, Pedir

Hora = Callable[..., datetime]
JSON = {"Accept": "application/json"}
PAGINAS = ["/", "/reservar/", "/mi-cita/", "/privacidad/", "/creditos/", "/tratamientos/corona/",
           "/cuenta/entrar/", "/cuenta/registro/", "/cuenta/recuperar/"]  # fmt: skip


@pytest.mark.parametrize("ruta", PAGINAS)
def test_cada_pagina_abre_y_respeta_la_politica(client: Client, clinica: None, ruta: str) -> None:
    respuesta = client.get(ruta)
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert client.head(ruta).status_code == 200  # así preguntan los buscadores y WhatsApp
    politica = respuesta["Content-Security-Policy"]
    assert "unsafe" not in politica
    assert "require-trusted-types-for 'script'" in politica
    assert "camera=()" in respuesta["Permissions-Policy"]
    assert respuesta["Cross-Origin-Resource-Policy"] == "same-origin"
    nonce = re.search(r"'nonce-([^']+)'", politica)
    assert nonce
    # Un estilo en línea o un guion sin nonce no funcionaría en el navegador.
    assert not re.search(r"\sstyle=|\son[a-z]+=", html)
    for guion in re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", html):
        assert nonce[1] in guion
    assert html.count("<h1") == 1
    assert '<html lang="es"' in html


def test_la_portada_trae_las_diez_secciones_en_orden(client: Client, clinica: None) -> None:
    html = client.get("/").content.decode()
    secciones = ["portada", "visita", "tratamientos", "experiencias", "laboratorio", "galeria",
                 "reservas", "ubicacion", "opiniones", "pie"]  # fmt: skip
    lugares = [html.index(f'id="{nombre}"') for nombre in secciones]
    assert lugares == sorted(lugares)
    for tratamiento in Tratamiento.objects.all():
        assert tratamiento.nombre in html
    assert "Opinión de muestra" in html
    assert "clínica inventada" in html


def test_todas_las_imagenes_son_webp_o_svg() -> None:
    fotos = [p for p in Path(settings.BASE_DIR / "static" / "img").rglob("*") if p.is_file()]
    assert len(fotos) > 40
    assert {p.suffix for p in fotos} <= {".webp", ".avif", ".svg"}


def test_no_falta_ningun_archivo_de_la_portada(client: Client, clinica: None) -> None:
    html = client.get("/").content.decode()
    rutas = set(re.findall(r"/static/((?:img|video|mapa)/[\w./-]+)", html))
    assert len(rutas) > 60
    faltan = [r for r in rutas if not (settings.BASE_DIR / "static" / r).exists()]
    assert not faltan


def test_reservar_desde_el_formulario(client: Client, datos: Datos) -> None:
    respuesta = client.post("/reservar/", datos(), headers=JSON)
    assert respuesta.status_code == 200
    cita = Cita.objects.get()
    assert respuesta.json()["enlace"] == f"{cita.get_absolute_url()}?nueva=1"
    pagina = client.get(respuesta.json()["enlace"]).content.decode()
    assert cita.codigo in pagina
    assert "Te esperamos" in pagina


def test_sin_javascript_tambien_se_reserva(client: Client, datos: Datos, lunes: date) -> None:
    pagina = client.get("/reservar/", {"tratamiento": "corona", "fecha": lunes.isoformat()})
    assert '<option value="' + lunes.isoformat() in pagina.content.decode()
    respuesta = client.post("/reservar/", datos(), follow=True)
    assert Cita.objects.get().codigo in respuesta.content.decode()


def test_los_errores_dicen_que_falta(client: Client, datos: Datos) -> None:
    malos = datos(nombre="", correo="ana@", telefono="12", acepto="")
    respuesta = client.post("/reservar/", malos, headers=JSON)
    assert respuesta.status_code == 400
    assert set(respuesta.json()["errores"]) == {"nombre", "correo", "telefono", "acepto"}
    assert not Cita.objects.exists()


def test_el_precio_no_viaja_en_el_formulario(client: Client, datos: Datos) -> None:
    client.post("/reservar/", datos(total="1", base="1", descuento="479", estado="atendida"))
    cita = Cita.objects.get()
    assert cita.total == 480
    assert cita.estado == Cita.Estado.CONFIRMADA


def test_si_alguien_se_adelanta_avisa_con_409(client: Client, datos: Datos) -> None:
    client.post("/reservar/", datos(), headers=JSON)
    respuesta = client.post("/reservar/", datos(), headers=JSON)
    assert respuesta.status_code == 409
    assert "Elige otra" in respuesta.json()["errores"]["inicio"][0]


def test_calendario_y_horas(client: Client, clinica: None, lunes: date) -> None:
    consulta = {"tratamiento": "corona", "mes": f"{lunes:%Y-%m}"}
    dias = client.get("/api/calendario/", consulta).json()["dias"]
    horas = client.get("/api/horas/", {**consulta, "fecha": lunes.isoformat()}).json()
    assert dias[lunes.isoformat()] == len(horas["horas"]) > 0
    assert horas["horas"][0]["inicio"].endswith("-06:00")
    assert horas["precio"]["total"] == 480


@pytest.mark.parametrize(
    "consulta",
    [
        "calendario/?tratamiento=corona",
        "calendario/?tratamiento=corona&mes=2026-13",
        "calendario/?tratamiento=corona&mes=0001-01",
        "calendario/?tratamiento=corona&mes=9999-12",
        "calendario/?tratamiento=nada&mes=2026-12",
        "horas/?tratamiento=corona&fecha=ayer",
        "cotizar/?tratamiento=",
    ],
)
def test_la_api_rechaza_lo_que_no_entiende(client: Client, clinica: None, consulta: str) -> None:
    respuesta = client.get(f"/api/{consulta}")
    assert respuesta.status_code == 400
    assert respuesta.json()["errores"]


def test_proximas_horas_de_todos(client: Client, clinica: None) -> None:
    proximas = client.get("/api/proximas/").json()["proximas"]
    assert set(proximas) == set(Tratamiento.objects.values_list("slug", flat=True))
    assert all(proximas.values())


def test_no_se_adivinan_cupones_probando(client: Client, clinica: None) -> None:
    consulta = {"tratamiento": "corona", "cupon": "NADA"}
    estados = [client.get("/api/cotizar/", consulta).status_code for _ in range(61)]
    assert estados[:60] == [400] * 60
    assert estados[60] == 429


def test_el_limite_no_se_salta_con_una_cabecera(client: Client, clinica: None) -> None:
    datos = {"codigo": "AAAAAA", "correo": "x@example.com"}
    for n in range(10):
        client.post("/mi-cita/", datos, headers={"X-Forwarded-For": f"1.1.1.{n}"})
    assert client.post("/mi-cita/", datos).status_code == 429


def test_con_nginx_delante_cada_visitante_tiene_su_limite(client: Client, clinica: None) -> None:
    datos = {"codigo": "AAAAAA", "correo": "x@example.com"}
    with override_settings(TRUSTED_PROXIES=1):
        for _ in range(10):
            client.post("/mi-cita/", datos, headers={"X-Forwarded-For": "9.9.9.9, 1.1.1.1"})
        bloqueado = client.post("/mi-cita/", datos, headers={"X-Forwarded-For": "8.8.8.8, 1.1.1.1"})
        libre = client.post("/mi-cita/", datos, headers={"X-Forwarded-For": "1.1.1.1, 2.2.2.2"})
    assert (bloqueado.status_code, libre.status_code) == (429, 200)


def test_buscar_pide_codigo_y_correo(client: Client, pedir: Pedir) -> None:
    cita = reservar(pedir())
    bien = client.post("/mi-cita/", {"codigo": cita.codigo.lower(), "correo": "ANA@example.com"})
    assert bien["Location"] == cita.get_absolute_url()
    mal = client.post("/mi-cita/", {"codigo": cita.codigo, "correo": "otra@example.com"})
    assert "No hay una cita" in mal.content.decode()


def test_cambiar_y_cancelar_desde_el_enlace(client: Client, pedir: Pedir, a_las: Hora) -> None:
    cita = reservar(pedir())
    enlace = cita.get_absolute_url()
    assert client.get(f"{enlace}cambiar/").status_code == 200
    client.post(f"{enlace}cambiar/", {"inicio": a_las(8).isoformat()})
    cita.refresh_from_db()
    assert cita.inicio == a_las(8)
    assert client.get(f"{enlace}cancelar/").status_code == 405  # un robot no cancela citas
    client.post(f"{enlace}cancelar/")
    cita.refresh_from_db()
    assert cita.estado == Cita.Estado.CANCELADA
    assert "cancelada" in client.get(enlace).content.decode()


def test_el_archivo_de_calendario(client: Client, pedir: Pedir) -> None:
    respuesta = client.get(f"{reservar(pedir()).get_absolute_url()}calendario.ics")
    texto = respuesta.content.decode()
    assert respuesta["Content-Type"].startswith("text/calendar")
    assert texto.startswith("BEGIN:VCALENDAR\r\n")
    assert texto.endswith("END:VCALENDAR\r\n")
    assert re.search(r"DTSTART:\d{8}T160000Z", texto)  # las 10:00 de Managua


def test_un_texto_con_html_se_muestra_como_texto(client: Client, pedir: Pedir) -> None:
    cita = reservar(pedir(nombre="<script>alert(1)</script>", nota="<b>hola</b>"))
    assert "<script>alert" not in client.get(cita.get_absolute_url()).content.decode()


def test_buscadores(client: Client, clinica: None) -> None:
    assert "Disallow: /cita/" in client.get("/robots.txt").content.decode()
    mapa = client.get("/sitemap.xml").content.decode()
    assert "/tratamientos/corona/" in mapa
    assert "/cuenta/" not in mapa


def test_un_tratamiento_oculto_desaparece(client: Client, clinica: None) -> None:
    client.get("/")  # deja la portada en caché
    Tratamiento.objects.get(slug="corona").delete()
    assert "/tratamientos/corona/" not in client.get("/").content.decode()
    assert client.get("/tratamientos/corona/").status_code == 404


def test_la_copia_para_go_live(clinica: None, tmp_path: Path) -> None:
    Cupon.objects.create(
        codigo="X", descripcion="x", valor=1, hasta=timezone.localdate() + timedelta(days=1)
    )
    (tmp_path / "vacia").mkdir()
    ajena = tmp_path / "ajena"
    ajena.mkdir()
    (ajena / "tesis.txt").write_text("no borrar")
    with pytest.raises(CommandError, match="otros archivos"):
        call_command("vista", destino=ajena, verbosity=0)
    assert (ajena / "tesis.txt").exists()
    call_command("vista", destino=tmp_path / "vacia", verbosity=0)
    assert "/vista.js" in (tmp_path / "vacia" / "index.html").read_text(encoding="utf-8")
    assert (tmp_path / "vacia" / "tratamientos" / "corona" / "index.html").exists()
    assert '"corona"' in (tmp_path / "vacia" / "datos.json").read_text(encoding="utf-8")


def test_el_enlace_privado_no_sale_pero_sus_formularios_si(pedir: Pedir, a_las: Hora) -> None:
    """Con «no-referrer» el navegador manda `Origin: null` y Django rechaza cambiar y cancelar."""
    cliente = Client(enforce_csrf_checks=True)
    enlace = reservar(pedir()).get_absolute_url()
    for ruta in (enlace, f"{enlace}cambiar/"):
        html = cliente.get(ruta).content.decode()
        assert '<meta name="referrer" content="same-origin">' in html
    token = re.search(r'name="csrfmiddlewaretoken" value="(\w+)"', html)
    assert token
    datos = {"inicio": a_las(8).isoformat(), "csrfmiddlewaretoken": token[1]}
    cambiar = f"{enlace}cambiar/"
    propio = {"Origin": "http://testserver"}
    assert cliente.post(cambiar, datos, headers={"Origin": "null"}).status_code == 403
    assert cliente.post(cambiar, {**datos, "csrfmiddlewaretoken": ""}).status_code == 403
    assert cliente.post(cambiar, datos, headers=propio).status_code == 302
