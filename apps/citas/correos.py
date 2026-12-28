"""Correos al paciente, como tareas de Django.

En desarrollo se ejecutan al momento y salen en la terminal. En producción basta con cambiar
`TASKS` a un backend con cola para que la página no espere al servidor de correo.
"""

from django.conf import settings
from django.core.mail import send_mail
from django.tasks import task
from django.template.loader import render_to_string

from apps.citas.models import Cita


def _enviar(pk: int, plantilla: str, asunto: str) -> None:
    cita = Cita.objects.select_related("tratamiento", "especialista").get(pk=pk)
    if cita.correo.endswith("@invalid"):  # sus datos ya se borraron
        return
    send_mail(
        subject=asunto.format(codigo=cita.codigo),
        message=render_to_string(
            f"correos/{plantilla}.txt",
            {"cita": cita, "sitio": settings.SITE_URL, "reglas": settings.REGLAS},
        ),
        from_email=None,
        recipient_list=[cita.correo],
    )


@task
def confirmar(pk: int) -> None:
    _enviar(pk, "confirmacion", "Tu cita en AcustikDent: {codigo}")


@task
def avisar_cambio(pk: int) -> None:
    _enviar(pk, "cambio", "Tu cita {codigo} cambió de hora")


@task
def avisar_cancelacion(pk: int) -> None:
    _enviar(pk, "cancelacion", "Cita {codigo} cancelada")
