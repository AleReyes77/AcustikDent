"""Fotos que se suben desde el panel: se revisan, se achican y se guardan en WebP."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from django.db.models.fields.files import FieldFile
from PIL import Image, ImageOps

LADO_MAXIMO = 1920
PESO_MAXIMO = 12 * 1024 * 1024
PESO_VIDEO = 60 * 1024 * 1024


def revisar_peso(archivo: FieldFile | UploadedFile[bytes]) -> None:
    if archivo.size and archivo.size > PESO_MAXIMO:
        raise ValidationError("La foto pesa más de 12 MB. Sube una versión más liviana.")


def revisar_video(archivo: FieldFile | UploadedFile[bytes]) -> None:
    if archivo.size and archivo.size > PESO_VIDEO:
        raise ValidationError("El video pesa más de 60 MB. Sube una versión más liviana.")
    inicio = archivo.read(12)
    archivo.seek(0)
    if inicio[4:8] != b"ftyp":
        raise ValidationError("El archivo no es un video MP4.")


def a_webp(archivo: FieldFile | UploadedFile[bytes]) -> ContentFile[bytes]:
    """Vuelve a dibujar la foto. Así también se borran la ubicación y los demás datos ocultos."""
    with Image.open(archivo) as original:
        foto = ImageOps.exif_transpose(original)
        foto.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
        salida = BytesIO()
        foto.convert("RGB").save(salida, "WEBP", quality=80, method=5)
    nombre = Path(archivo.name or "foto").stem
    return ContentFile(salida.getvalue(), name=f"{nombre}.webp")
