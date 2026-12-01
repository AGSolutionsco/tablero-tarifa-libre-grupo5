
import pytest

from semaforos import obtener_semaforo


@pytest.mark.parametrize(
    "indicador, valor, esperado",
    [
        ("viajes_completados", 90, "verde"),
        ("viajes_completados", 80, "amarillo"),
        ("viajes_completados", 70, "rojo"),

        ("espera_promedio", 7, "verde"),
        ("espera_promedio", 10, "amarillo"),
        ("espera_promedio", 14, "rojo"),

        ("cancelaciones", 8, "verde"),
        ("cancelaciones", 12, "amarillo"),
        ("cancelaciones", 16, "rojo"),

        ("aprovechamiento", 55, "verde"),
        ("aprovechamiento", 45, "amarillo"),
        ("aprovechamiento", 35, "rojo"),

        ("sin_conductor", 8, "verde"),
        ("sin_conductor", 15, "amarillo"),
        ("sin_conductor", 20, "rojo"),

        ("desviacion_tarifa", 7, "verde"),
        ("desviacion_tarifa", 15, "amarillo"),
        ("desviacion_tarifa", 25, "rojo"),
    ]
)
def test_semaforos(indicador, valor, esperado):
    assert obtener_semaforo(indicador, valor) == esperado


def test_indicador_desconocido():
    with pytest.raises(ValueError):
        obtener_semaforo("indicador_inexistente", 50)


def test_valor_invalido():
    with pytest.raises(ValueError):
        obtener_semaforo("viajes_completados", None)
