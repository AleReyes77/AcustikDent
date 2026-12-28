from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar

from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import SafeString

from apps.citas.models import Horario
from apps.clinica.models import (
    Comodidad,
    ConFoto,
    Especialista,
    Material,
    Medio,
    Opinion,
    Tratamiento,
)


class ConFotoAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_editable: ClassVar[list[str]] = ["orden", "visible"]
    readonly_fields: ClassVar[list[str]] = ["vista_previa"]

    @admin.display(description="foto")
    def miniatura(self, objeto: ConFoto) -> SafeString | str:
        if not objeto.imagen_chica:
            return ""
        return format_html('<img class="miniatura" src="{}" alt="">', objeto.imagen_chica)

    @admin.display(description="foto actual")
    def vista_previa(self, objeto: ConFoto) -> SafeString | str:
        if not objeto.imagen:
            return "Todavía no hay foto."
        return format_html('<img class="vista-previa" src="{}" alt="">', objeto.imagen)


@admin.register(Tratamiento)
class TratamientoAdmin(ConFotoAdmin):
    list_display = ["miniatura", "nombre", "precio", "duracion", "orden", "visible"]
    list_display_links = ["nombre"]
    list_editable = ["precio", "duracion", "orden", "visible"]
    prepopulated_fields: ClassVar[dict[str, Sequence[str]]] = {"slug": ("nombre",)}
    search_fields = ["nombre"]


class HorarioEnLinea(admin.TabularInline):  # type: ignore[type-arg]
    model = Horario
    extra = 0


@admin.register(Especialista)
class EspecialistaAdmin(ConFotoAdmin):
    list_display = ["miniatura", "nombre", "cargo", "orden", "visible"]
    list_display_links = ["nombre"]
    prepopulated_fields: ClassVar[dict[str, Sequence[str]]] = {"slug": ("nombre",)}
    filter_horizontal = ["tratamientos"]
    inlines = [HorarioEnLinea]
    search_fields = ["nombre"]


@admin.register(Material, Comodidad)
class ConNombreAdmin(ConFotoAdmin):
    list_display = ["miniatura", "nombre", "orden", "visible"]
    list_display_links = ["nombre"]


@admin.register(Medio)
class MedioAdmin(ConFotoAdmin):
    list_display = ["miniatura", "titulo", "es_video", "orden", "visible"]
    list_display_links = ["titulo"]

    @admin.display(description="video", boolean=True)
    def es_video(self, medio: Medio) -> bool:
        return bool(medio.video)


@admin.register(Opinion)
class OpinionAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["autor", "tratamiento", "muestra", "orden", "visible"]
    list_editable = ["orden", "visible"]
    list_filter = ["muestra"]
