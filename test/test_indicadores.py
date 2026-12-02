
import pytest
from datetime import date

from indicadores import (
    INDICADORES,
    construir_consulta,
    calcular_indicador,
    calcular_todos,
)


# ------------------------------------------------------------------
# Conexión simulada para probar sin PostgreSQL
# ------------------------------------------------------------------

class CursorFalso:
    def __init__(self, resultado, registro):
        self.resultado = resultado
        self.registro = registro

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, consulta, parametros):
        self.registro.append((consulta, parametros))

    def fetchone(self):
        return self.resultado


class ConexionFalsa:
    def __init__(self, resultados):
        self.resultados = iter(resultados)
        self.consultas = []

    def cursor(self):
        resultado = next(self.resultados)
        return CursorFalso(resultado, self.consultas)


# ------------------------------------------------------------------
# Pruebas de construcción SQL
# ------------------------------------------------------------------

@pytest.mark.parametrize(
    "indicador",
    list(INDICADORES.keys())
)
def test_todos_los_indicadores_construyen_consulta(indicador):

    consulta, parametros = construir_consulta(
        indicador,
        "2026-05-01",
        "2026-05-31",
        "Z05"
    )

    assert "SELECT" in consulta
    assert "WHERE" in consulta
    assert isinstance(parametros, tuple)
    assert "Z05" in parametros
    assert len(parametros) == 3


def test_consulta_de_aprovechamiento_usa_conductor():

    consulta, parametros = construir_consulta(
        "aprovechamiento",
        "2026-05-01",
        "2026-05-31",
        "Z05"
    )

    assert "conexion_semanal c" in consulta
    assert "INNER JOIN conductor d" in consulta
    assert "d.cod_zona_habitual" in consulta

    # La semana se atribuye al periodo en que comienza.
    assert "c.semana >= %s" in consulta
    assert "c.semana < %s" in consulta
    assert "INTERVAL '6 days'" not in consulta

    assert parametros == (
        date(2026, 5, 1),
        date(2026, 6, 1),
        "Z05"
    )


def test_indicadores_de_solicitudes_usan_zona_origen():

    consulta, parametros = construir_consulta(
        "viajes_completados",
        "2026-05-01",
        "2026-05-31",
        "Z05"
    )

    assert "s.cod_zona_origen = %s" in consulta


def test_consulta_usa_parametros_y_no_inserta_zona():

    consulta, parametros = construir_consulta(
        "sin_conductor",
        "2026-05-01",
        "2026-05-31",
        "Z05"
    )

    assert "Z05" not in consulta
    assert "Z05" in parametros


def test_indicador_desconocido():

    with pytest.raises(ValueError):
        construir_consulta("indicador_inexistente")


# ------------------------------------------------------------------
# Pruebas de ejecución simulada
# ------------------------------------------------------------------

def test_calcular_indicador_devuelve_resultado_y_semaforo():

    conn = ConexionFalsa([(90.0,)])

    resultado = calcular_indicador(
        conn,
        "viajes_completados",
        "2026-05-01",
        "2026-05-31",
        "Z05"
    )

    assert resultado["valor"] == 90.0
    assert resultado["semaforo"] == "verde"
    assert resultado["indicador"] == "viajes_completados"
    assert resultado["meta"] == "≥ 85 %"


def test_indicador_sin_datos():

    conn = ConexionFalsa([(None,)])

    resultado = calcular_indicador(
        conn,
        "viajes_completados"
    )

    assert resultado["valor"] is None
    assert resultado["semaforo"] is None


def test_calcular_todos_los_indicadores():

    valores = [
        (90.0,),
        (7.0,),
        (5.0,),
        (55.0,),
        (8.0,),
        (7.0,),
    ]

    conn = ConexionFalsa(valores)

    resultados = calcular_todos(
        conn,
        "2026-05-01",
        "2026-05-31",
        "Z05"
    )

    assert len(resultados) == 6

    assert resultados["viajes_completados"]["semaforo"] == "verde"
    assert resultados["espera_promedio"]["semaforo"] == "verde"
    assert resultados["cancelaciones"]["semaforo"] == "verde"
    assert resultados["aprovechamiento"]["semaforo"] == "verde"
    assert resultados["sin_conductor"]["semaforo"] == "verde"
    assert resultados["desviacion_tarifa"]["semaforo"] == "verde"

    assert len(conn.consultas) == 6

