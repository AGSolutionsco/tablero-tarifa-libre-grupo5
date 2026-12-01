
"""Lógica central de semáforos para el tablero Tarifa Libre."""

import math


# Límites aprobados en el Momento 1.
# Cada regla recibe el valor numérico del indicador.

REGLAS_SEMAFORO = {
    "viajes_completados": lambda v: (
        "verde" if v >= 85 else
        "amarillo" if v >= 75 else
        "rojo"
    ),

    "espera_promedio": lambda v: (
        "verde" if v <= 8 else
        "amarillo" if v <= 12 else
        "rojo"
    ),

    "cancelaciones": lambda v: (
        "verde" if v < 10 else
        "amarillo" if v < 15 else
        "rojo"
    ),

    "aprovechamiento": lambda v: (
        "verde" if v >= 50 else
        "amarillo" if v >= 40 else
        "rojo"
    ),

    "sin_conductor": lambda v: (
        "verde" if v <= 10 else
        "amarillo" if v <= 18 else
        "rojo"
    ),

    "desviacion_tarifa": lambda v: (
        "verde" if v <= 10 else
        "amarillo" if v <= 20 else
        "rojo"
    ),
}


def obtener_semaforo(indicador, valor):
    """
    Recibe el identificador de un indicador y su valor.
    Devuelve: verde, amarillo o rojo.
    """

    if indicador not in REGLAS_SEMAFORO:
        raise ValueError(
            f"Indicador desconocido: {indicador}"
        )

    if valor is None or isinstance(valor, bool):
        raise ValueError("El indicador no tiene un valor válido.")

    try:
        numero = float(valor)
    except (TypeError, ValueError):
        raise ValueError("El valor del indicador debe ser numérico.")

    if not math.isfinite(numero):
        raise ValueError("El valor debe ser un número finito.")

    return REGLAS_SEMAFORO[indicador](numero)
