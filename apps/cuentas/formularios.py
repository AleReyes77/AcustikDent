from __future__ import annotations

from typing import Any

from django import forms
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm

from apps.citas.formularios import TELEFONO
from apps.cuentas.models import Persona


class RegistroForm(BaseUserCreationForm):  # type: ignore[type-arg]
    telefono = forms.CharField(label="Teléfono", max_length=30, validators=[TELEFONO])

    class Meta:
        model = Persona
        fields = ("nombre", "email", "telefono")

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **{"label_suffix": "", **kwargs})
        self.fields["email"].widget.attrs.pop("autofocus", None)  # el primer campo es el nombre
        self.fields[
            "password1"
        ].help_text = "Al menos 8 caracteres. Que no sean solo números ni una de las más usadas."
        self.fields["password2"].label = "Repite la contraseña"
        self.fields["password2"].help_text = ""

    def clean_email(self) -> str:
        correo: str = self.cleaned_data["email"].lower()
        if Persona.objects.filter(email=correo).exists():
            raise forms.ValidationError(
                "Ya hay una cuenta con ese correo. Entra o recupera la clave."
            )
        return correo


class EntrarForm(AuthenticationForm):
    error_messages = {
        "invalid_login": "El correo o la contraseña no coinciden.",
        "inactive": "Esta cuenta está cerrada.",
    }

    def clean(self) -> dict[str, Any]:
        if correo := self.cleaned_data.get("username"):
            self.cleaned_data["username"] = correo.lower()
        return super().clean()


class DatosForm(forms.ModelForm):  # type: ignore[type-arg]
    telefono = forms.CharField(label="Teléfono", max_length=30, validators=[TELEFONO])

    class Meta:
        model = Persona
        fields = ("nombre", "telefono")
