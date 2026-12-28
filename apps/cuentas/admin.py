from __future__ import annotations

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.cuentas.formularios import RegistroForm
from apps.cuentas.models import Persona


@admin.register(Persona)
class PersonaAdmin(UserAdmin):  # type: ignore[type-arg]
    ordering = ["nombre"]
    list_display = ["nombre", "email", "telefono", "is_staff", "date_joined"]
    list_filter = ["is_staff", "is_active", "groups"]
    search_fields = ["nombre", "email", "telefono"]
    add_form = RegistroForm
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Datos", {"fields": ("nombre", "telefono")}),
        ("Permisos", {"fields": ("is_active", "is_staff", "is_superuser", "groups")}),
        ("Fechas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"fields": ("nombre", "email", "telefono", "password1", "password2")}),)
