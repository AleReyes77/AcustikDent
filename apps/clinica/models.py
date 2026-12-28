"""Lo que la clínica muestra: tratamientos, especialistas, materiales, galería y opiniones."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, ClassVar

from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.fields.files import FieldFile
from django.templatetags.static import static
from django.urls import reverse

from apps.clinica.imagenes import a_webp, revisar_peso, revisar_video


class Ordenado(models.Model):
    orden = models.PositiveSmallIntegerField("orden", default=0)
    visible = models.BooleanField("visible en el sitio", default=True)

    class Meta:
        abstract = True
        ordering: ClassVar[list[str]] = ["orden", "pk"]


class ConFoto(models.Model):
    """Una foto del sitio (`base`) que se puede reemplazar subiendo otra desde el panel."""

    base = models.CharField("foto del sitio", max_length=60, blank=True, help_text="static/img")
    foto = models.ImageField(
        "reemplazar foto", upload_to="fotos/%Y/", blank=True, validators=[revisar_peso]
    )

    class Meta:
        abstract = True

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Solo lo recién subido: lo ya guardado no se comprime dos veces.
        archivo: FieldFile = self.foto
        if archivo and not archivo._committed:  # type: ignore[attr-defined]
            nueva = a_webp(archivo)
            archivo.save(nueva.name or "foto.webp", nueva, save=False)
        super().save(*args, **kwargs)

    @property
    def imagen(self) -> str:
        if self.foto:
            return self.foto.url
        return static(f"img/{self.base}.webp") if self.base else ""

    @property
    def imagen_chica(self) -> str:
        if self.foto:
            return self.foto.url
        return static(f"img/{self.base}-m.webp") if self.base else ""


class Tratamiento(ConFoto, Ordenado):
    slug = models.SlugField("dirección", unique=True)
    nombre = models.CharField("nombre", max_length=80)
    frase = models.CharField("frase", max_length=140)
    descripcion = models.TextField("descripción")
    pasos = models.TextField("qué pasa en la cita", help_text="Un paso por línea.")
    duracion = models.PositiveSmallIntegerField(
        "duración en minutos", validators=[MinValueValidator(15), MaxValueValidator(240)]
    )
    precio = models.DecimalField(
        "precio", max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal(0))]
    )
    precio_nota = models.CharField("nota del precio", max_length=40, blank=True)

    class Meta(Ordenado.Meta):
        verbose_name = "tratamiento"
        verbose_name_plural = "tratamientos"

    def __str__(self) -> str:
        return self.nombre

    def get_absolute_url(self) -> str:
        return reverse("clinica:tratamiento", args=[self.slug])

    @property
    def lista_de_pasos(self) -> list[str]:
        return [paso.strip() for paso in self.pasos.splitlines() if paso.strip()]

    @property
    def atencion(self) -> str:
        """La foto de alguien recibiendo este tratamiento. Va en pareja con la de la pieza."""
        pieza = self.base.removeprefix("pieza-")
        return static(f"img/atencion-{pieza}.webp") if pieza != self.base else ""

    @property
    def relieve(self) -> str:
        return "" if self.foto or not self.base else static(f"img/{self.base}-relieve.webp")


class Especialista(ConFoto, Ordenado):
    slug = models.SlugField("dirección", unique=True)
    nombre = models.CharField("nombre", max_length=80)
    cargo = models.CharField("especialidad", max_length=80)
    frase = models.CharField("frase", max_length=200)
    tratamientos = models.ManyToManyField(
        Tratamiento, verbose_name="tratamientos que atiende", related_name="especialistas"
    )

    class Meta(Ordenado.Meta):
        verbose_name = "especialista"
        verbose_name_plural = "especialistas"

    def __str__(self) -> str:
        return self.nombre


class Material(ConFoto, Ordenado):
    nombre = models.CharField("nombre", max_length=60)
    uso = models.CharField("para qué sirve", max_length=140)
    resistencia = models.CharField("resistencia", max_length=60)
    aspecto = models.CharField("cómo se ve", max_length=140)

    class Meta(Ordenado.Meta):
        verbose_name = "material"
        verbose_name_plural = "materiales"

    def __str__(self) -> str:
        return self.nombre


class Comodidad(ConFoto, Ordenado):
    nombre = models.CharField("nombre", max_length=60)
    texto = models.CharField("texto", max_length=220)
    video_base = models.CharField("video del sitio", max_length=60, blank=True)

    class Meta(Ordenado.Meta):
        verbose_name = "experiencia"
        verbose_name_plural = "experiencias"

    def __str__(self) -> str:
        return self.nombre

    @property
    def video(self) -> str:
        return static(f"video/{self.video_base}.mp4") if self.video_base else ""


class Medio(ConFoto, Ordenado):
    """Una foto de la galería. Con video, la foto es la portada."""

    titulo = models.CharField("qué se ve", max_length=120)
    video_base = models.CharField("video del sitio", max_length=60, blank=True)
    video_subido = models.FileField(
        "subir video",
        upload_to="videos/%Y/",
        blank=True,
        validators=[FileExtensionValidator(["mp4"]), revisar_video],
    )

    class Meta(Ordenado.Meta):
        verbose_name = "foto o video"
        verbose_name_plural = "galería"

    def __str__(self) -> str:
        return self.titulo

    @property
    def video(self) -> str:
        if self.video_subido:
            return self.video_subido.url
        return static(f"video/{self.video_base}.mp4") if self.video_base else ""


class Opinion(Ordenado):
    autor = models.CharField("quién", max_length=60)
    texto = models.TextField("qué dijo", max_length=400)
    tratamiento = models.ForeignKey(
        Tratamiento, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="tratamiento"
    )
    muestra = models.BooleanField(
        "es de muestra", default=False, help_text="El sitio avisa que no es de un paciente real."
    )

    class Meta(Ordenado.Meta):
        verbose_name = "opinión"
        verbose_name_plural = "opiniones"

    def __str__(self) -> str:
        return f"{self.autor}: {self.texto[:50]}"
