from datetime import date, datetime

import pytest

from detalle import (
    COLUMNAS_DETALLE,
    obtener_detalle_por_zona,
    obtener_detalle_por_zona_hora,
)


class CursorFalso:
    def __init__(self, conn):
        self.conn = conn
        self.description = [(nombre,) for nombre in COLUMNAS_DETALLE]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, consulta, parametros):
        self.conn.consultas.append((consulta, parametros))

    def fetchall(self):
        return self.conn.resultados


class ConexionFalsa:
    def __init__(self, resultados=None):
        self.resultados = resultados or []
        self.consultas = []

    def cursor(self):
        return CursorFalso(self)


def fila_ejemplo(estado="Sin conductor", id_viaje="VJ0001"):
    return (
        id_viaje,
        datetime(2026, 10, 15, 21, 30),
        "Suroccidente",
        "Centro",
        estado,
        None if estado == "Sin conductor" else "CD0001",
        None if estado == "Sin conductor" else 5.0,
        8000,
        8500.0,
        None if estado == "Sin conductor" else 8500.0,
    )


def test_detalle_por_zona_devuelve_diccionarios():
    conn = ConexionFalsa([fila_ejemplo()])

    resultado = obtener_detalle_por_zona(
        conn, "2026-10-01", "2026-10-31", "z06"
    )

    assert len(resultado) == 1
    assert resultado[0]["id_viaje"] == "VJ0001"
    assert resultado[0]["estado"] == "Sin conductor"
    assert resultado[0]["zona_origen"] == "Suroccidente"


def test_detalle_por_zona_usa_fechas_inclusivas_y_zona_normalizada():
    conn = ConexionFalsa()

    obtener_detalle_por_zona(
        conn, "2026-10-01", "2026-10-31", "z09"
    )

    consulta, parametros = conn.consultas[0]
    assert "s.estado = 'Sin conductor'" in consulta
    assert parametros == (
        date(2026, 10, 1),
        date(2026, 11, 1),
        "Z09",
    )


def test_detalle_por_zona_hora_incluye_todos_los_estados():
    conn = ConexionFalsa([
        fila_ejemplo("Sin conductor", "VJ0001"),
        fila_ejemplo("Completado", "VJ0002"),
    ])

    resultado = obtener_detalle_por_zona_hora(
        conn, "2026-10-01", "2026-10-31", "Z06", 21
    )

    assert len(resultado) == 2
    assert {fila["estado"] for fila in resultado} == {
        "Sin conductor", "Completado"
    }


def test_detalle_por_zona_hora_parametriza_zona_y_hora():
    conn = ConexionFalsa()

    obtener_detalle_por_zona_hora(
        conn, "2026-10-01", "2026-10-31", "Z06", 21
    )

    consulta, parametros = conn.consultas[0]
    assert "EXTRACT(HOUR FROM s.fecha_hora_solicitud) = %s" in consulta
    assert "s.cod_zona_origen = %s" in consulta
    assert parametros == (
        date(2026, 10, 1),
        date(2026, 11, 1),
        "Z06",
        21,
    )


def test_rechaza_periodo_sin_fechas():
    conn = ConexionFalsa()

    with pytest.raises(ValueError, match="fecha inicial y una fecha final"):
        obtener_detalle_por_zona(conn, None, "2026-10-31", "Z09")

    assert conn.consultas == []


def test_rechaza_periodo_invertido():
    conn = ConexionFalsa()

    with pytest.raises(ValueError, match="posterior"):
        obtener_detalle_por_zona(
            conn, "2026-11-01", "2026-10-01", "Z09"
        )

    assert conn.consultas == []


def test_rechaza_todas_las_zonas_para_detalle():
    conn = ConexionFalsa()

    with pytest.raises(ValueError, match="zona concreta"):
        obtener_detalle_por_zona(
            conn, "2026-10-01", "2026-10-31", "Todas"
        )

    assert conn.consultas == []


@pytest.mark.parametrize("hora", [-1, 24, 21.5, "21", True, None])
def test_rechaza_hora_invalida(hora):
    conn = ConexionFalsa()

    with pytest.raises(ValueError, match="entero entre 0 y 23"):
        obtener_detalle_por_zona_hora(
            conn, "2026-10-01", "2026-10-31", "Z06", hora
        )

    assert conn.consultas == []


def test_acepta_hora_cero():
    conn = ConexionFalsa()

    obtener_detalle_por_zona_hora(
        conn, "2026-10-01", "2026-10-31", "Z06", 0
    )

    assert conn.consultas[0][1][-1] == 0
