"""Reglas de la clínica, con tipos y en un solo lugar."""

from dataclasses import dataclass
from datetime import time
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class Reglas:
    moneda: str = "USD"
    # La agenda se reparte en casillas de este tamaño. Una cita ocupa varias seguidas.
    minutos_por_casilla: int = 15
    # Pausa entre pacientes: nadie se cruza en la sala.
    minutos_de_pausa: int = 15
    # Cada cuánto se ofrece una hora de inicio.
    minutos_entre_opciones: int = 30
    dias_de_agenda: int = 90
    # Con menos aviso no da tiempo de preparar la cabina.
    horas_de_aviso: int = 3
    # Hasta cuándo se cambia o cancela en línea.
    horas_para_cambiar: int = 24
    # Parte del precio que se puede adelantar con la pasarela de pago.
    anticipo: Decimal = Decimal("0.20")
    apertura: time = time(8, 0)
    cierre: time = time(18, 0)
