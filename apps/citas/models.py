"""La agenda: horarios, cierres, tarifas por fecha, cupones y citas."""

from __future__ import annotations

import secrets
import uuid
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone

from apps.clinica.models import Especialista, Tratamiento

# Sin letras ni números que se confundan al dictarlos por teléfono.
LETRAS = "ACDEFHJKLMNPRTUVWXY3479"


def nuevo_codigo() -> str:
    return "".join(secrets.choice(LETRAS) for _ in range(6))


class Horario(models.Model):
    class Dia(models.IntegerChoices):
        LUNES = 0, "lunes"
        MARTES = 1, "martes"
        MIERCOLES = 2, "miércoles"
        JUEVES = 3, "jueves"
        VIERNES = 4, "viernes"
        SABADO = 5, "sábado"
        DOMINGO = 6, "domingo"

    especialista = models.ForeignKey(
        Especialista, on_delete=models.CASCADE, related_name="horarios"
    )
    dia = models.PositiveSmallIntegerField("día", choices=Dia.choices)
    desde = models.TimeField("desde")
    hasta = models.TimeField("hasta")

    class Meta:
        verbose_name = "horario"
        verbose_name_plural = "horarios"
        ordering = ["especialista", "dia", "desde"]
        constraints = [
            models.UniqueConstraint(fields=["especialista", "dia", "desde"], name="horario_unico"),
            models.CheckConstraint(condition=Q(hasta__gt=F("desde")), name="horario_en_orden"),
        ]

    def __str__(self) -> str:
        return f"{self.get_dia_display()} {self.desde:%H:%M} a {self.hasta:%H:%M}"


class Cierre(models.Model):
    """Vacaciones, feriados o una reunión. Sin especialista, cierra toda la clínica."""

    especialista = models.ForeignKey(
        Especialista,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="cierres",
        help_text="Déjalo vacío para cerrar toda la clínica.",
    )
    desde = models.DateTimeField("desde")
    hasta = models.DateTimeField("hasta")
    motivo = models.CharField("motivo", max_length=120)

    class Meta:
        verbose_name = "cierre"
        verbose_name_plural = "cierres"
        ordering = ["-desde"]
        constraints = [
            models.CheckConstraint(condition=Q(hasta__gt=F("desde")), name="cierre_en_orden"),
        ]

    def __str__(self) -> str:
        return f"{self.motivo} ({self.especialista or 'toda la clínica'})"


class Temporada(models.Model):
    """Cambia los precios entre dos fechas: 0.85 baja 15 %, 1.10 sube 10 %."""

    nombre = models.CharField("nombre", max_length=60)
    desde = models.DateField("desde")
    hasta = models.DateField("hasta")
    factor = models.DecimalField(
        "factor",
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.30")), MaxValueValidator(Decimal("2.00"))],
    )

    class Meta:
        verbose_name = "temporada"
        verbose_name_plural = "temporadas"
        ordering = ["desde"]
        constraints = [
            models.CheckConstraint(condition=Q(hasta__gte=F("desde")), name="temporada_en_orden"),
        ]

    def __str__(self) -> str:
        return self.nombre

    def clean(self) -> None:
        if not (self.desde and self.hasta):
            return
        cruce = Temporada.objects.filter(desde__lte=self.hasta, hasta__gte=self.desde)
        if choque := cruce.exclude(pk=self.pk).first():
            raise ValidationError(f"Se cruza con «{choque}». Cada fecha tiene una sola tarifa.")


class Cupon(models.Model):
    class Tipo(models.TextChoices):
        PORCENTAJE = "porcentaje", "porcentaje"
        MONTO = "monto", "monto fijo"

    codigo = models.CharField("código", max_length=20, unique=True)
    descripcion = models.CharField("descripción", max_length=120)
    tipo = models.CharField("tipo", max_length=12, choices=Tipo.choices, default=Tipo.PORCENTAJE)
    valor = models.DecimalField(
        "valor", max_digits=7, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    desde = models.DateField("válido desde", default=date.today)
    hasta = models.DateField("válido hasta")
    minimo = models.DecimalField("compra mínima", max_digits=8, decimal_places=2, default=0)
    usos_maximos = models.PositiveIntegerField("usos máximos", default=100)
    activo = models.BooleanField("activo", default=True)
    tratamientos = models.ManyToManyField(
        Tratamiento, blank=True, help_text="Vacío: sirve para todos.", related_name="cupones"
    )

    class Meta:
        verbose_name = "cupón"
        verbose_name_plural = "cupones"
        ordering = ["codigo"]

    def __str__(self) -> str:
        return self.codigo

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.codigo = self.codigo.strip().upper()
        super().save(*args, **kwargs)

    def clean(self) -> None:
        if self.tipo == self.Tipo.PORCENTAJE and self.valor and self.valor > 100:
            raise ValidationError({"valor": "Un porcentaje no pasa de 100."})

    @property
    def usos(self) -> int:
        return self.citas.exclude(estado=Cita.Estado.CANCELADA).count()


class Cita(models.Model):
    class Estado(models.TextChoices):
        CONFIRMADA = "confirmada", "confirmada"
        ATENDIDA = "atendida", "atendida"
        AUSENTE = "ausente", "no llegó"
        CANCELADA = "cancelada", "cancelada"

    codigo = models.CharField("código", max_length=6, unique=True, default=nuevo_codigo)
    # Va en el enlace del correo: quien lo tiene puede ver y cambiar la cita.
    clave = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    # Un doble clic manda dos veces el mismo valor y solo crea una cita.
    envio = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    estado = models.CharField(
        "estado", max_length=12, choices=Estado.choices, default=Estado.CONFIRMADA
    )
    especialista = models.ForeignKey(Especialista, on_delete=models.PROTECT, related_name="citas")
    tratamiento = models.ForeignKey(Tratamiento, on_delete=models.PROTECT, related_name="citas")
    persona = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="citas",
        verbose_name="cuenta",
    )
    inicio = models.DateTimeField("inicio", db_index=True)
    fin = models.DateTimeField("fin")

    nombre = models.CharField("nombre", max_length=120)
    correo = models.EmailField("correo")
    telefono = models.CharField("teléfono", max_length=30)
    nota = models.CharField("nota", max_length=300, blank=True)

    # Los importes se guardan: cambiar un precio no altera las citas ya hechas.
    base = models.DecimalField("precio", max_digits=8, decimal_places=2)
    temporada = models.CharField("temporada", max_length=60, blank=True)
    ajuste = models.DecimalField("ajuste de temporada", max_digits=8, decimal_places=2, default=0)
    cupon = models.ForeignKey(
        Cupon, on_delete=models.PROTECT, null=True, blank=True, related_name="citas"
    )
    descuento = models.DecimalField("descuento", max_digits=8, decimal_places=2, default=0)
    total = models.DecimalField("total", max_digits=8, decimal_places=2)
    pagado = models.DecimalField("pagado", max_digits=8, decimal_places=2, default=0)
    pago_referencia = models.CharField("referencia del pago", max_length=120, blank=True)

    creada = models.DateTimeField("creada", auto_now_add=True)
    cambiada = models.DateTimeField("cambiada", auto_now=True)

    class Meta:
        verbose_name = "cita"
        verbose_name_plural = "citas"
        ordering = ["-inicio"]
        indexes = [models.Index(fields=["correo", "codigo"])]
        constraints = [
            models.CheckConstraint(condition=Q(fin__gt=F("inicio")), name="cita_en_orden"),
            models.CheckConstraint(condition=Q(total__gte=0), name="cita_total_positivo"),
        ]

    def __str__(self) -> str:
        return f"{self.codigo}, {timezone.localtime(self.inicio):%d/%m %H:%M}"

    def get_absolute_url(self) -> str:
        return reverse("citas:detalle", args=[self.clave])

    @property
    def saldo(self) -> Decimal:
        return max(Decimal(0), self.total - self.pagado)

    @property
    def anticipo(self) -> Decimal:
        return (self.total * settings.REGLAS.anticipo).quantize(Decimal("0.01"))

    @property
    def se_puede_cambiar(self) -> bool:
        limite = self.inicio - timedelta(hours=settings.REGLAS.horas_para_cambiar)
        return self.estado == self.Estado.CONFIRMADA and timezone.now() < limite


class Casilla(models.Model):
    """Un trozo de agenda ocupado. La base de datos no deja que dos citas usen el mismo."""

    especialista = models.ForeignKey(Especialista, on_delete=models.CASCADE)
    inicio = models.DateTimeField()
    cita = models.ForeignKey(Cita, on_delete=models.CASCADE, related_name="casillas")

    class Meta:
        verbose_name = "casilla"
        verbose_name_plural = "casillas"
        constraints = [
            models.UniqueConstraint(fields=["especialista", "inicio"], name="una_cita_por_casilla")
        ]

    def __str__(self) -> str:
        return f"{self.especialista}, {timezone.localtime(self.inicio):%d/%m %H:%M}"
