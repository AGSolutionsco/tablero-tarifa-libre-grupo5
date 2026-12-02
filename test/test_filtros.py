
from datetime import date

import pytest

from filtros import (
    convertir_fecha,
    normalizar_zona,
    normalizar_filtros,
    construir_condiciones_sql,
)


# ------------------------------------------------------------------
# Pruebas de conversión de fechas
# ------------------------------------------------------------------

def test_convertir_fecha():
    assert convertir_fecha("2026-05-10") == date(2026, 5, 10)


def test_fecha_vacia():
    assert convertir_fecha(None) is None


def test_fecha_invalida():
    with pytest.raises(ValueError):
        convertir_fecha("10/05/2026")


# ------------------------------------------------------------------
# Pruebas de zonas
# ------------------------------------------------------------------

def test_normalizar_zona():
    assert normalizar_zona("z05") == "Z05"


def test_todas_las_zonas():
    assert normalizar_zona("Todas") is None
    assert normalizar_zona(None) is None


def test_zona_invalida():
    with pytest.raises(ValueError):
        normalizar_zona("Z99X")


# ------------------------------------------------------------------
# Pruebas de normalización de filtros
# ------------------------------------------------------------------

def test_fecha_inicial_posterior():
    with pytest.raises(ValueError):
        normalizar_filtros(
            "2026-06-10",
            "2026-05-10",
            "Z05"
        )


# ------------------------------------------------------------------
# Pruebas de construcción SQL para solicitudes
# ------------------------------------------------------------------

def test_filtros_sql_solicitudes():
    sql, parametros = construir_condiciones_sql(
        fecha_columna="s.fecha_hora_solicitud",
        zona_columna="s.cod_zona_origen",
        fecha_inicio="2026-05-01",
        fecha_fin="2026-05-31",
        zona="Z05"
    )

    assert "s.fecha_hora_solicitud >= %s" in sql
    assert "s.fecha_hora_solicitud < %s" in sql
    assert "s.cod_zona_origen = %s" in sql

    assert parametros == (
        date(2026, 5, 1),
        date(2026, 6, 1),
        "Z05"
    )


def test_filtros_sql_sin_zona():
    sql, parametros = construir_condiciones_sql(
        fecha_columna="s.fecha_hora_solicitud",
        zona_columna="s.cod_zona_origen",
        fecha_inicio="2026-05-01",
        fecha_fin="2026-05-31",
        zona="Todas"
    )

    assert "s.cod_zona_origen" not in sql

    assert parametros == (
        date(2026, 5, 1),
        date(2026, 6, 1)
    )


# ------------------------------------------------------------------
# Pruebas de conexiones semanales
# ------------------------------------------------------------------

def test_filtro_semanal_incluye_primera_semana_proyecto():

    sql, parametros = construir_condiciones_sql(
        fecha_columna="c.semana",
        zona_columna="d.cod_zona_habitual",
        fecha_inicio="2025-11-01",
        fecha_fin="2025-11-30",
        zona="Z05",
        periodo_semanal=True
    )

    assert "c.semana >= %s" in sql
    assert "c.semana < %s" in sql
    assert "d.cod_zona_habitual = %s" in sql

    assert parametros == (
        date(2025, 10, 27),
        date(2025, 12, 1),
        "Z05"
    )


def test_filtro_semanal_otro_mes_no_se_modifica():

    sql, parametros = construir_condiciones_sql(
        fecha_columna="c.semana",
        zona_columna="d.cod_zona_habitual",
        fecha_inicio="2026-05-01",
        fecha_fin="2026-05-31",
        zona="Z05",
        periodo_semanal=True
    )

    assert "c.semana >= %s" in sql
    assert "c.semana < %s" in sql

    assert parametros == (
        date(2026, 5, 1),
        date(2026, 6, 1),
        "Z05"
    )


# ------------------------------------------------------------------
# Pruebas de seguridad SQL
# ------------------------------------------------------------------

def test_columna_sql_invalida():
    with pytest.raises(ValueError):
        construir_condiciones_sql(
            fecha_columna="s.fecha; DROP TABLE solicitud",
            zona_columna="s.cod_zona_origen"
        )


def test_columna_sql_no_es_texto():
    with pytest.raises(ValueError):
        construir_condiciones_sql(
            fecha_columna=None,
            zona_columna="s.cod_zona_origen"
        )
