"""La cuenta de cada persona. Se entra con el correo, no con un nombre de usuario."""

from __future__ import annotations

from typing import Any, ClassVar

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class PersonaManager(BaseUserManager["Persona"]):
    use_in_migrations = True

    def create_user(self, email: str, password: str | None = None, **extra: Any) -> Persona:
        if not email:
            raise ValueError("Falta el correo.")
        persona = self.model(email=email.strip().lower(), **extra)
        persona.set_password(password)
        persona.save(using=self._db)
        return persona

    def create_superuser(self, email: str, password: str | None = None, **extra: Any) -> Persona:
        return self.create_user(
            email, password, **{"is_staff": True, "is_superuser": True, **extra}
        )


class Persona(AbstractUser):
    username = None  # type: ignore[assignment]
    first_name = None  # type: ignore[assignment]
    last_name = None  # type: ignore[assignment]
    email = models.EmailField("correo", unique=True)
    nombre = models.CharField("nombre", max_length=120)
    telefono = models.CharField("teléfono", max_length=30, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: ClassVar[list[str]] = ["nombre"]
    objects: ClassVar[PersonaManager] = PersonaManager()

    class Meta:
        verbose_name = "persona"
        verbose_name_plural = "personas"

    def __str__(self) -> str:
        return self.nombre or self.email

    def get_full_name(self) -> str:
        return self.nombre

    def get_short_name(self) -> str:
        return self.nombre.split(" ")[0]
