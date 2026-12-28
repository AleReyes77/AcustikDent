"""Fechas para los formularios."""

from datetime import datetime

from django import template
from django.utils import timezone

register = template.Library()


@register.filter
def momento(valor: datetime) -> str:
    """La hora en ISO con su zona, como la espera el formulario."""
    return timezone.localtime(valor).isoformat()
