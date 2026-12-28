"""Difumina los datos escritos en la radiografía que se ve en un video: son de una persona real.

Uso: python scripts/media/borrar_texto.py ENTRADA.mp4 SALIDA.mp4
Sigue la placa cuadro a cuadro, porque la mano se mueve.
"""

import sys

import cv2
import numpy as np

# Sobre el primer cuadro, de 0 a 1: la placa entera y la franja con los datos.
PLACA = np.float32([[0.25, 0.49], [0.61, 0.50], [0.61, 0.96], [0.25, 0.95]])
FRANJA = np.float32([[0.262, 0.522], [0.612, 0.552], [0.61, 0.632], [0.262, 0.612]])


def main(entrada: str, salida: str) -> None:
    video = cv2.VideoCapture(entrada)
    ancho, alto = int(video.get(3)), int(video.get(4))
    escala = np.float32([ancho, alto])
    escribe = cv2.VideoWriter(salida, cv2.VideoWriter_fourcc(*"mp4v"), video.get(5), (ancho, alto))
    antes, puntos, franja = None, None, FRANJA * escala
    placa = PLACA * escala / 2  # se sigue a media resolución: alcanza y es mucho más rápido
    while True:
        hay, cuadro = video.read()
        if not hay:
            break
        gris = cv2.cvtColor(cv2.resize(cuadro, None, fx=0.5, fy=0.5), cv2.COLOR_BGR2GRAY)
        if antes is not None:
            nuevos, bien, _ = cv2.calcOpticalFlowPyrLK(antes, gris, puntos, None, winSize=(21, 21))
            firmes = bien.ravel() == 1
            giro, _ = cv2.estimateAffinePartial2D(puntos[firmes], nuevos[firmes])
            if giro is not None:
                franja = cv2.transform(franja[None] / 2, giro)[0] * 2
                placa = cv2.transform(placa[None], giro)[0]
        zona = cv2.fillConvexPoly(np.zeros_like(gris), np.int32(placa), 255)
        puntos = cv2.goodFeaturesToTrack(gris, 220, 0.01, 9, mask=zona)
        antes = gris
        x, y, w, h = cv2.boundingRect(np.int32(franja))
        x, y = max(0, x - 20), max(0, y - 20)
        zona = cuadro[y : y + h + 40, x : x + w + 40]
        borde = cv2.fillConvexPoly(
            np.zeros(zona.shape[:2], np.uint8), np.int32(franja) - (x, y), 255
        )
        peso = cv2.GaussianBlur(borde, (0, 0), 5)[..., None].astype(np.float32) / 255
        # La mediana borra las letras, que son finas y claras, y conserva el negro de la placa.
        liso = cv2.resize(cv2.medianBlur(cv2.resize(zona, None, fx=0.25, fy=0.25), 13),
                          zona.shape[1::-1], interpolation=cv2.INTER_CUBIC)  # fmt: skip
        zona[:] = np.uint8(zona * (1 - peso) + liso * peso)
        escribe.write(cuadro)
    escribe.release()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
