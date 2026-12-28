"""La portada se arma con datos guardados en caché: al cambiar algo en el panel, se olvida."""

from typing import Any

from django.core.cache import cache
from django.db.models.signals import m2m_changed, post_delete, post_save

from apps.clinica import models

CLAVE = "clinica:portada"


def olvidar(**_: Any) -> None:
    cache.delete(CLAVE)


for modelo in (
    models.Tratamiento,
    models.Especialista,
    models.Material,
    models.Comodidad,
    models.Medio,
    models.Opinion,
):
    post_save.connect(olvidar, sender=modelo, dispatch_uid=f"olvidar-{modelo.__name__}")
    post_delete.connect(olvidar, sender=modelo, dispatch_uid=f"olvidar-{modelo.__name__}-borrar")
m2m_changed.connect(
    olvidar, sender=models.Especialista.tratamientos.through, dispatch_uid="olvidar-m2m"
)
