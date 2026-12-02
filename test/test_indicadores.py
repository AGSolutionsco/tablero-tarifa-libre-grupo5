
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



# ------------------------------------------------------------------
# Comprobación automática contra un cálculo manual con datos pequeños
# ------------------------------------------------------------------

import sqlite3


class CursorSQLite:
    """Adaptador mínimo para ejecutar el SELECT generado en SQLite.

    La consulta de viajes completados usa SQL estándar (CASE, SUM,
    COUNT y NULLIF). Solo se adapta el marcador de parámetros de
    psycopg2 (%s) al marcador posicional de sqlite3 (?).
    """

    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._cursor.close()
        return False

    def execute(self, consulta, parametros):
        consulta_sqlite = consulta.replace("%s", "?")
        parametros_sqlite = tuple(
            valor.isoformat() if isinstance(valor, date) else valor
            for valor in parametros
        )
        self._cursor.execute(consulta_sqlite, parametros_sqlite)

    def fetchone(self):
        return self._cursor.fetchone()


class ConexionSQLite:
    """Expone la interfaz cursor() que necesita calcular_indicador."""

    def __init__(self, conexion):
        self._conexion = conexion

    def cursor(self):
        return CursorSQLite(self._conexion.cursor())

    def close(self):
        self._conexion.close()


def test_viajes_completados_coincide_con_calculo_manual_en_datos_pequenos():
    """Ejecuta el SQL del indicador y lo contrasta con el cálculo manual."""

    filas = [
        ("2026-05-03", "Z05", "Completado"),
        ("2026-05-04", "Z05", "Completado"),
        ("2026-05-05", "Z05", "Sin conductor"),
        ("2026-05-06", "Z05", "Cancelado por pasajero"),
        ("2026-05-07", "Z06", "Completado"),  # Otra zona: se excluye.
        ("2026-04-30", "Z05", "Completado"),  # Fuera del periodo: se excluye.
    ]

    # Cálculo manual independiente aplicando el mismo periodo y la zona
    # seleccionada, sin utilizar la consulta SQL.
    filas_filtradas = [
        fila for fila in filas
        if "2026-05-01" <= fila[0] < "2026-06-01" and fila[1] == "Z05"
    ]
    total_solicitudes = len(filas_filtradas)
    viajes_completados = sum(estado == "Completado" for _, _, estado in filas_filtradas)
    valor_manual = 100.0 * viajes_completados / total_solicitudes

    conexion_sqlite = sqlite3.connect(":memory:")
    try:
        conexion_sqlite.execute(
            """CREATE TABLE solicitud (
                fecha_hora_solicitud TEXT NOT NULL,
                cod_zona_origen TEXT NOT NULL,
                estado TEXT NOT NULL
            )"""
        )
        conexion_sqlite.executemany(
            "INSERT INTO solicitud VALUES (?, ?, ?)",
            filas,
        )
        conexion_sqlite.commit()

        resultado = calcular_indicador(
            ConexionSQLite(conexion_sqlite),
            "viajes_completados",
            "2026-05-01",
            "2026-05-31",
            "Z05",
        )

        assert total_solicitudes == 4
        assert viajes_completados == 2
        assert valor_manual == 50.0
        assert resultado["valor"] == pytest.approx(valor_manual)
    finally:
        conexion_sqlite.close()
