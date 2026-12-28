"""Las cifras del inicio del panel."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django import template
from django.db.models import Count, Q, Sum
from django.utils import timezone

from apps.citas.models import Cita

register = template.Library()


@register.simple_tag
def resumen_del_panel() -> dict[str, Any]:
    hoy = timezone.localdate()
    vivas = Cita.objects.exclude(estado=Cita.Estado.CANCELADA)
    mes = Cita.objects.filter(inicio__date__gte=hoy - timedelta(days=30), inicio__date__lte=hoy)
    cuenta = mes.aggregate(
        todas=Count("pk", filter=~Q(estado=Cita.Estado.CANCELADA)),
        ausentes=Count("pk", filter=Q(estado=Cita.Estado.AUSENTE)),
        ingresos=Sum("total", filter=Q(estado=Cita.Estado.ATENDIDA)),
    )
    return {
        "hoy": vivas.filter(inicio__date=hoy).count(),
        "semana": vivas.filter(
            inicio__date__gte=hoy, inicio__date__lt=hoy + timedelta(days=7)
        ).count(),
        "ausencias": round(100 * cuenta["ausentes"] / cuenta["todas"]) if cuenta["todas"] else 0,
        "ingresos": cuenta["ingresos"] or 0,
        "siguientes": vivas.filter(inicio__gte=timezone.now())
        .select_related("tratamiento", "especialista")
        .order_by("inicio")[:6],
    }
