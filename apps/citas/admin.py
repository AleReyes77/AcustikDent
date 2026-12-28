"""El panel de recepción."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, ClassVar
from uuid import uuid4

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import SafeString

from apps.citas.exportar import citas_csv
from apps.citas.models import Cierre, Cita, Cupon, Horario, Temporada
from apps.citas.precios import CuponInvalido
from apps.citas.servicios import HoraOcupada, Solicitud, borrar_datos, cancelar, reservar
from apps.clinica.models import Especialista

Estado = Cita.Estado


class AltaForm(forms.ModelForm):  # type: ignore[type-arg]
    """Una cita tomada por teléfono. Pasa por las mismas reglas que las de la web."""

    codigo_cupon = forms.CharField(label="Cupón", max_length=20, required=False)

    class Meta:
        model = Cita
        fields = ("tratamiento", "especialista", "inicio", "nombre", "correo", "telefono", "nota")

    def clean(self) -> dict[str, Any]:
        datos: dict[str, Any] = super().clean() or self.cleaned_data
        if self.errors:
            return datos
        pedido = Solicitud(
            tratamiento=datos["tratamiento"],
            especialista=datos["especialista"],
            inicio=datos["inicio"],
            nombre=datos["nombre"],
            correo=datos["correo"],
            telefono=datos["telefono"],
            nota=datos["nota"],
            cupon=datos["codigo_cupon"],
            envio=uuid4(),
            desde_panel=True,
        )
        try:
            self.hecha = reservar(pedido)
        except HoraOcupada:
            self.add_error("inicio", "A esa hora no hay lugar con ese especialista.")
        except CuponInvalido as error:
            self.add_error("codigo_cupon", str(error))
        return datos


@admin.register(Cita)
class CitaAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["codigo", "cuando", "nombre", "tratamiento", "especialista", "marca", "total"]
    list_filter = ["estado", "especialista", "tratamiento", "inicio"]
    list_select_related = ["tratamiento", "especialista", "cupon"]
    search_fields = ["codigo", "nombre", "correo", "telefono"]
    date_hierarchy = "inicio"
    actions = ["marcar_atendida", "marcar_ausente", "cancelar_citas", "descargar", "quitar_datos"]
    editables: ClassVar[tuple[str, ...]] = ("nombre", "correo", "telefono", "nota", "pagado")
    fieldsets = (
        (None, {"fields": ("codigo", "estado", "tratamiento", "especialista", "inicio", "fin")}),
        ("Paciente", {"fields": ("nombre", "correo", "telefono", "nota", "enlace")}),
        (
            "Cuenta",
            {"fields": ("base", "temporada", "ajuste", "cupon", "descuento", "total", "pagado")},
        ),
    )

    def get_fieldsets(self, request: HttpRequest, obj: Cita | None = None) -> Any:
        if obj:
            return self.fieldsets
        return ((None, {"fields": (*AltaForm.Meta.fields, "codigo_cupon")}),)

    def get_form(
        self, request: HttpRequest, obj: Cita | None = None, change: bool = False, **kwargs: Any
    ) -> Any:
        if obj is None:
            kwargs["form"] = AltaForm
            kwargs["fields"] = None
        return super().get_form(request, obj, change, **kwargs)

    def get_readonly_fields(self, request: HttpRequest, obj: Cita | None = None) -> Any:
        if obj is None:
            return ()
        campos = [campo for _, grupo in self.fieldsets for campo in grupo["fields"]]
        return [campo for campo in campos if campo not in self.editables]

    def save_model(self, request: HttpRequest, obj: Cita, form: Any, change: bool) -> None:
        if change:
            super().save_model(request, obj, form, change)
        else:  # ya la creó `reservar`, con su precio y su lugar en la agenda
            obj.__dict__.update(form.hecha.__dict__)

    def has_delete_permission(self, request: HttpRequest, obj: Cita | None = None) -> bool:
        return False  # se cancelan o se borran sus datos: la cuenta queda

    @admin.display(description="cuándo", ordering="inicio")
    def cuando(self, cita: Cita) -> str:
        return f"{timezone.localtime(cita.inicio):%d/%m/%Y %H:%M}"

    @admin.display(description="estado", ordering="estado")
    def marca(self, cita: Cita) -> SafeString:
        return format_html(
            '<span class="estado estado--{}">{}</span>', cita.estado, cita.get_estado_display()
        )

    @admin.display(description="página del paciente")
    def enlace(self, cita: Cita) -> SafeString:
        return format_html('<a href="{}">Ver, mover o cancelar</a>', cita.get_absolute_url())

    def _marcar(self, request: HttpRequest, citas: QuerySet[Cita], estado: str) -> None:
        total = citas.filter(estado__in=[Estado.CONFIRMADA, Estado.ATENDIDA, Estado.AUSENTE])
        messages.success(request, f"{total.update(estado=estado)} citas actualizadas.")

    @admin.action(description="Marcar como atendidas", permissions=["change"])
    def marcar_atendida(self, request: HttpRequest, citas: QuerySet[Cita]) -> None:
        self._marcar(request, citas, Estado.ATENDIDA)

    @admin.action(description="Marcar que no llegaron", permissions=["change"])
    def marcar_ausente(self, request: HttpRequest, citas: QuerySet[Cita]) -> None:
        self._marcar(request, citas, Estado.AUSENTE)

    @admin.action(description="Cancelar y avisar por correo", permissions=["change"])
    def cancelar_citas(self, request: HttpRequest, citas: QuerySet[Cita]) -> None:
        pendientes = list(citas.filter(estado=Estado.CONFIRMADA))
        for cita in pendientes:
            cancelar(cita, desde_panel=True)
        messages.success(request, f"{len(pendientes)} citas canceladas.")

    @admin.action(description="Descargar para Excel", permissions=["view"])
    def descargar(self, request: HttpRequest, citas: QuerySet[Cita]) -> HttpResponse:
        return citas_csv(citas)

    @admin.action(description="Borrar los datos del paciente", permissions=["change"])
    def quitar_datos(self, request: HttpRequest, citas: QuerySet[Cita]) -> None:
        pasadas = list(citas.exclude(estado=Estado.CONFIRMADA, inicio__gte=timezone.now()))
        for cita in pasadas:
            borrar_datos(cita)
        saltadas = citas.count() - len(pasadas)
        messages.success(request, f"Datos borrados en {len(pasadas)} citas.")
        if saltadas:
            messages.warning(request, f"{saltadas} citas pendientes no se tocaron.")

    # --- La agenda del día ---------------------------------------------------------------------

    def get_urls(self) -> list[Any]:
        vista = self.admin_site.admin_view(self.agenda)
        return [path("agenda/", vista, name="citas_agenda"), *super().get_urls()]

    def agenda(self, request: HttpRequest) -> HttpResponse:
        if not self.has_view_permission(request):
            return HttpResponse(status=403)
        try:
            dia = date.fromisoformat(request.GET.get("dia", ""))
        except ValueError:
            dia = timezone.localdate()
        contexto = {
            **self.admin_site.each_context(request),
            "title": "Agenda del día",
            "dia": dia,
            "ayer": dia - timedelta(days=1),
            "manana": dia + timedelta(days=1),
            "columnas": columnas(dia),
            "horas": range(settings.REGLAS.apertura.hour, settings.REGLAS.cierre.hour + 1),
        }
        return TemplateResponse(request, "admin/agenda.html", contexto)


def columnas(dia: date) -> list[dict[str, Any]]:
    """Cada especialista con sus citas, y en qué cuarto de hora empieza cada una."""
    abre = settings.REGLAS.apertura.hour
    citas = Cita.objects.filter(inicio__date=dia).exclude(estado=Estado.CANCELADA)
    por_quien: dict[int, list[dict[str, Any]]] = {}
    for cita in citas.select_related("tratamiento").order_by("inicio"):
        inicio: datetime = timezone.localtime(cita.inicio)
        minutos = (inicio.hour - abre) * 60 + inicio.minute
        por_quien.setdefault(cita.especialista_id, []).append(
            {
                "cita": cita,
                "fila": minutos // 15 + 1,
                "alto": round((cita.fin - cita.inicio).total_seconds() / 900),
                "enlace": reverse("admin:citas_cita_change", args=[cita.pk]),
            }
        )
    return [
        {"especialista": e, "citas": por_quien.get(e.pk, [])}
        for e in Especialista.objects.filter(visible=True)
    ]


@admin.register(Cierre)
class CierreAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["motivo", "especialista", "desde", "hasta"]
    list_filter = ["especialista"]

    def save_model(self, request: HttpRequest, obj: Cierre, form: Any, change: bool) -> None:
        super().save_model(request, obj, form, change)
        afectadas = Cita.objects.filter(
            estado=Estado.CONFIRMADA, inicio__lt=obj.hasta, fin__gt=obj.desde
        )
        if obj.especialista:
            afectadas = afectadas.filter(especialista=obj.especialista)
        if total := afectadas.count():
            messages.warning(
                request, f"Hay {total} citas ya dadas en esas fechas. Muévelas o cancélalas."
            )


@admin.register(Horario)
class HorarioAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["especialista", "dia", "desde", "hasta"]
    list_filter = ["especialista", "dia"]


@admin.register(Temporada)
class TemporadaAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["nombre", "desde", "hasta", "factor"]


@admin.register(Cupon)
class CuponAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["codigo", "descripcion", "tipo", "valor", "desde", "hasta", "uso", "activo"]
    list_filter = ["activo", "tipo"]
    filter_horizontal = ["tratamientos"]

    @admin.display(description="usos")
    def uso(self, cupon: Cupon) -> str:
        return f"{cupon.usos} de {cupon.usos_maximos}"


admin.site.site_header = "AcustikDent, panel de la clínica"
admin.site.site_title = "AcustikDent"
admin.site.index_title = "Hoy en la clínica"
