"""Lo que escribe el paciente, revisado antes de tocar la agenda."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from django import forms
from django.core.validators import RegexValidator
from django.utils import timezone

from apps.citas.models import Cita
from apps.citas.servicios import Solicitud
from apps.clinica.models import Especialista, Tratamiento
from apps.cuentas.models import Persona

TELEFONO = RegexValidator(
    r"^\+?[\d\s().-]{8,20}$", "Escribe un teléfono válido, por ejemplo 8888 0000."
)


class MomentoField(forms.DateTimeField):
    """Una hora en formato ISO, como la entrega la API."""

    def to_python(self, value: Any) -> datetime | None:
        if not value:
            return None
        try:
            momento = datetime.fromisoformat(str(value))
        except ValueError as error:
            raise forms.ValidationError("Elige una de las horas libres.") from error
        return momento if timezone.is_aware(momento) else timezone.make_aware(momento)


class ConsultaForm(forms.Form):
    """Parámetros comunes de la API: qué tratamiento y con quién."""

    tratamiento = forms.ModelChoiceField(
        Tratamiento.objects.filter(visible=True),
        to_field_name="slug",
        error_messages={
            "required": "Elige un tratamiento.",
            "invalid_choice": "Elige un tratamiento.",
        },
    )
    especialista = forms.ModelChoiceField(
        Especialista.objects.filter(visible=True), to_field_name="slug", required=False
    )


class CitaForm(ConsultaForm):
    inicio = MomentoField(error_messages={"required": "Elige el día y la hora."})
    nombre = forms.CharField(max_length=120, error_messages={"required": "Escribe tu nombre."})
    correo = forms.EmailField(
        error_messages={
            "required": "Escribe tu correo.",
            "invalid": "Revisa el correo: falta algo.",
        }
    )
    telefono = forms.CharField(
        max_length=30, validators=[TELEFONO], error_messages={"required": "Escribe tu teléfono."}
    )
    nota = forms.CharField(max_length=300, required=False)
    cupon = forms.CharField(max_length=20, required=False)
    envio = forms.UUIDField()
    acepto = forms.BooleanField(
        error_messages={"required": "Para guardar tu cita necesitamos que aceptes el aviso."}
    )

    def solicitud(self, persona: Persona | None) -> Solicitud:
        datos = {k: v for k, v in self.cleaned_data.items() if k != "acepto"}
        return Solicitud(**datos, persona=persona)


class BuscarForm(forms.Form):
    codigo = forms.CharField(max_length=6, error_messages={"required": "Escribe el código."})
    correo = forms.EmailField(error_messages={"required": "Escribe el correo de la cita."})

    def buscar(self) -> Cita | None:
        return Cita.objects.filter(
            codigo=self.cleaned_data["codigo"].strip().upper(),
            correo=self.cleaned_data["correo"].lower(),
        ).first()
