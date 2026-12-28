"""Revela las fotos originales: encuadre, tono común, relieve y WebP en dos tamaños.

Uso: python scripts/media/fotos.py CARPETA_DE_ORIGINALES [NOMBRE …]
Los originales no están en el repositorio; docs/creditos.md dice de dónde sale cada uno.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

SALIDA = Path(__file__).resolve().parents[2] / "static" / "img"
SOMBRA = np.array([12, 17, 21], np.float32) / 255  # BGR: el negro cálido del sitio
LUZ = np.array([206, 231, 244], np.float32) / 255  # BGR: marfil

FIELTRO = np.array([0.80, 1.02, 0.95], np.float32)  # BGR: el matiz del verde, sin su oscuridad
MARFIL = np.array([0.90, 1.0, 1.035], np.float32)

# nombre: (ancho, cuánto se tiñe hacia la paleta, exposición)
ESCENAS = {
    "llegada": (1920, 0.12, 0.95), "escucha": (1920, 0.72, 0.86), "trabajo": (1920, 0.35, 1.15),
    "laboratorio": (1920, 0.25, 1.0), "esmalte": (1920, 0.45, 1.05),
    "seda-clara": (1920, 0.35, 1.12), "seda-negra": (1920, 0.45, 1.0),
    "sala": (1600, 0.12, 0.95), "audifonos": (1600, 0.30, 1.1),
    "te": (1600, 0.15, 1.05), "pantalla": (1600, 0.20, 1.0),
    "taller": (1600, 0.35, 1.05),
    "mat-disilicato": (1400, 0.40, 1.1), "mat-zirconio": (1400, 0.40, 1.1),
    "mat-feldespato": (1400, 0.40, 1.05), "mat-resina": (1400, 0.35, 1.05),
    "pan-de-oro": (1600, 0.0, 0.95),
    "cabina": (1600, 0.70, 1.0), "puerta": (1600, 0.15, 1.1),
    "cuerdas": (1600, 0.35, 0.95), "madera": (1600, 0.10, 0.95),
    "costillas": (1600, 0.10, 0.95), "curva": (1600, 0.15, 1.0),
    "sofa": (1600, 0.30, 1.1),
}  # fmt: skip
# Dentistas con pacientes. El azul de guantes y uniformes se lleva al verde de fieltro; la piel
# queda como estaba. nombre: (ancho, tinte, exposición, gama, cuánto se apaga el azul, recorte)
ATENCION = {
    "portada-1": (1920, 0.20, 0.96, 1.3, 0.92, (0.0, 0.0, 1.0, 1.0)),
    "portada-2": (1920, 0.40, 1.0, 1.25, 0.92, (0.12, 0.0, 1.0, 1.0)),
    "despedida": (1920, 0.30, 1.02, 1.15, 0.9, (0.0, 0.05, 0.92, 1.0)),
    "sedacion": (1600, 0.26, 1.0, 1.1, 0.95, (0.0, 0.0, 1.0, 1.0)),
    "esp-1": (1400, 0.40, 0.95, 1.3, 0.92, (0.30, 0.0, 0.94, 1.0)),
    "esp-2": (1400, 0.42, 1.0, 1.2, 0.9, (0.26, 0.0, 0.96, 1.0)),
    "esp-3": (1400, 0.26, 1.0, 1.15, 0.95, (0.14, 0.0, 0.80, 1.0)),
    "esp-4": (1400, 0.34, 0.92, 1.35, 0.95, (0.30, 0.04, 0.98, 1.0)),
    "atencion-limpieza": (1500, 0.48, 1.0, 1.15, 0.9, (0.04, 0.0, 0.78, 1.0)),
    "atencion-blanqueamiento": (1500, 0.16, 1.08, 1.0, 0.95, (0.0, 0.0, 1.0, 1.0)),
    "atencion-carillas": (1500, 0.26, 0.96, 1.25, 0.9, (0.0, 0.0, 1.0, 1.0)),
    "atencion-implante": (1500, 0.34, 0.95, 1.25, 0.95, (0.0, 0.0, 1.0, 1.0)),
    "atencion-corona": (1500, 0.55, 0.95, 1.25, 0.95, (0.0, 0.0, 1.0, 1.0)),
    "atencion-alineadores": (1500, 0.36, 0.95, 1.2, 0.95, (0.0, 0.0, 1.0, 1.0)),
    "atencion-endodoncia": (1500, 0.20, 1.05, 1.05, 0.95, (0.0, 0.0, 1.0, 1.0)),
    "atencion-resina": (1500, 0.30, 0.88, 1.55, 0.9, (0.0, 0.0, 1.0, 1.0)),
    "lampara": (1600, 0.26, 1.0, 1.15, 0.95, (0.0, 0.0, 1.0, 1.0)),
    "revision": (1600, 0.34, 0.95, 1.2, 0.95, (0.0, 0.0, 1.0, 1.0)),
}
# Gafetes con el nombre de otra clínica o de una persona: (x, y, ancho, alto) sobre la foto entera.
TAPAR = {"portada-1": (0.666, 0.393, 0.124, 0.112)}
PIEZAS = ("limpieza", "blanqueamiento", "carillas", "implante", "corona", "alineadores",
          "endodoncia", "resina")  # fmt: skip
# Fotos que ordenan una transición: solo importa su claridad.
MASCARAS = ("gota", "arena", "espuma", "listones", "costillas", "seda-negra", "pan-de-oro")


def tono(foto: np.ndarray, cuanto: float, exposicion: float) -> np.ndarray:
    imagen = np.clip(foto.astype(np.float32) / 255 * exposicion, 0, 1)
    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)[..., None]
    return np.clip(imagen * (1 - cuanto) + (SOMBRA + (LUZ - SOMBRA) * gris) * cuanto, 0, 1)


def suave(desde: float, hasta: float, valor: np.ndarray) -> np.ndarray:
    paso = np.clip((valor - desde) / (hasta - desde), 0, 1)
    return paso * paso * (3 - 2 * paso)


def calido(foto: np.ndarray, cuanto: float, exposicion: float, gama: float,
           frio: float) -> np.ndarray:  # fmt: skip
    imagen = np.clip(foto.astype(np.float32) / 255 * exposicion, 0, 1) ** gama
    hsv = cv2.cvtColor(np.float32(imagen), cv2.COLOR_BGR2HSV)
    matiz, fuerza = hsv[..., 0], hsv[..., 1]
    peso = suave(62, 92, matiz) * (1 - suave(290, 330, matiz)) * suave(0.02, 0.14, fuerza) * frio
    gris = cv2.cvtColor(np.float32(imagen), cv2.COLOR_BGR2GRAY)[..., None]
    claro = suave(0.25, 0.75, gris)  # lo claro va a marfil: una mascarilla no queda verde
    tinta = FIELTRO * (1 - claro) + MARFIL * claro
    imagen = imagen * (1 - peso[..., None]) + gris * tinta * peso[..., None]
    return tono(imagen * 255, cuanto, 1.0)


def tabla(destino: Path, *luz: float) -> None:
    """El mismo tono en un archivo .cube, para que los videos salgan iguales a las fotos."""
    n = 33
    eje = np.linspace(0, 255, n, dtype=np.float32)
    azul, verde, rojo = np.meshgrid(eje, eje, eje, indexing="ij")
    lista = calido(np.dstack([azul.ravel(), verde.ravel(), rojo.ravel()]), *luz).reshape(-1, 3)
    filas = "\n".join(f"{r:.5f} {v:.5f} {a:.5f}" for a, v, r in lista)
    destino.write_text(f"LUT_3D_SIZE {n}\n{filas}\n")


def tapar(foto: np.ndarray, caja: tuple[float, float, float, float]) -> np.ndarray:
    alto, ancho = foto.shape[:2]
    x, y, w, h = (round(v * lado) for v, lado in zip(caja, (ancho, alto, ancho, alto), strict=True))
    zona = foto[y : y + h, x : x + w]
    claro = np.uint8(cv2.cvtColor(zona, cv2.COLOR_BGR2GRAY) > 62) * 255
    claro = cv2.dilate(claro, np.ones((21, 21), np.uint8))
    foto[y : y + h, x : x + w] = cv2.inpaint(zona, claro, 9, cv2.INPAINT_TELEA)
    return foto


def guardar(imagen: np.ndarray, nombre: str, ancho: int, calidad: int) -> None:
    alto = round(imagen.shape[0] * ancho / imagen.shape[1])
    chica = cv2.resize(imagen, (ancho, alto), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(SALIDA / f"{nombre}.webp"), np.uint8(chica * 255 + 0.5),
                [cv2.IMWRITE_WEBP_QUALITY, calidad])  # fmt: skip


def leer(origen: Path, nombre: str) -> np.ndarray:
    foto = cv2.imread(str(origen / f"{nombre}.jpg"))
    if foto is None:
        raise FileNotFoundError(nombre)
    return foto


def escena(origen: Path, nombre: str) -> str:
    ancho, cuanto, exposicion = ESCENAS[nombre]
    imagen = tono(leer(origen, nombre), cuanto, exposicion)
    guardar(imagen, nombre, ancho, 78)
    guardar(imagen, f"{nombre}-m", 960, 72)
    return nombre


def atencion(origen: Path, nombre: str) -> str:
    ancho, cuanto, exposicion, gama, frio, (x0, y0, x1, y1) = ATENCION[nombre]
    foto = leer(origen, nombre)
    if nombre in TAPAR:
        foto = tapar(foto, TAPAR[nombre])
    alto_total, ancho_total = foto.shape[:2]
    foto = foto[round(y0 * alto_total) : round(y1 * alto_total),
                round(x0 * ancho_total) : round(x1 * ancho_total)]  # fmt: skip
    imagen = calido(foto, cuanto, exposicion, gama, frio)
    guardar(imagen, nombre, ancho, 78)
    guardar(imagen, f"{nombre}-m", 960, 72)
    return nombre


def pieza(origen: Path, nombre: str) -> str:
    """La foto sobre negro y su relieve: abombado hacia el centro más el detalle de la luz."""
    imagen = tono(leer(origen, f"pieza-{nombre}"), 0.22, 1.12)
    gris = cv2.cvtColor(np.float32(imagen), cv2.COLOR_BGR2GRAY)
    # El fondo de estudio no es negro puro: se baja para que se funda con la página.
    piso = float(np.percentile(gris, 25))
    imagen = imagen * np.clip((gris - piso * 1.05) / max(0.10, piso), 0, 1)[..., None] ** 0.8
    chico = cv2.resize(gris, (640, round(640 * gris.shape[0] / gris.shape[1])))
    silueta = np.uint8(cv2.GaussianBlur(chico, (0, 0), 5) > max(0.16, piso * 2.2))
    silueta = cv2.morphologyEx(silueta, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))
    lejos = cv2.distanceTransform(silueta, cv2.DIST_L2, 5)
    domo = np.sqrt(np.clip(lejos / max(1, np.percentile(lejos[lejos > 0], 96)), 0, 1))
    relieve = 0.62 * domo + 0.38 * cv2.GaussianBlur(chico, (0, 0), 3) * silueta
    guardar(imagen, f"pieza-{nombre}", 1500, 82)
    guardar(imagen, f"pieza-{nombre}-m", 900, 76)
    guardar(cv2.GaussianBlur(np.float32(relieve), (0, 0), 6), f"pieza-{nombre}-relieve", 512, 80)
    return nombre


def mascara(origen: Path, nombre: str) -> str:
    """Claridad pareja de 0 a 1: así la transición avanza al mismo ritmo en toda la foto."""
    gris = cv2.cvtColor(leer(origen, nombre), cv2.COLOR_BGR2GRAY)
    gris = cv2.resize(gris, (1024, 576), interpolation=cv2.INTER_AREA)
    pareja = cv2.createCLAHE(3.0, (6, 6)).apply(gris)
    pareja = cv2.equalizeHist(cv2.GaussianBlur(pareja, (0, 0), 1.2))
    cv2.imwrite(str(SALIDA / f"mascara-{nombre}.webp"), pareja, [cv2.IMWRITE_WEBP_QUALITY, 70])
    return nombre


if __name__ == "__main__":
    carpeta = Path(sys.argv[1])
    solo = sys.argv[2:]
    tabla(carpeta / "tono.cube", 0.20, 1.12, 1.35, 0.9)
    SALIDA.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as grupo:
        lote = [(atencion, n) for n in ATENCION] + [(escena, n) for n in ESCENAS]
        lote += [(pieza, n) for n in PIEZAS] + [(mascara, n) for n in MASCARAS]
        tareas = [grupo.submit(f, carpeta, n) for f, n in lote if not solo or n in solo]
        print(len([t.result() for t in tareas]), "fotos reveladas")
