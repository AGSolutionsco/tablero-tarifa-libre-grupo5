
"""Consultas SQL de los seis indicadores de Tarifa Libre."""

from filtros import construir_condiciones_sql
from semaforos import obtener_semaforo


# Metas aprobadas en el Momento 1.
# Las metas de los dos últimos indicadores son propuestas del grupo.

INDICADORES = {
    "viajes_completados": {
        "nombre": "Viajes completados",
        "meta": "≥ 85 %",
        "unidad": "%",
    },
    "espera_promedio": {
        "nombre": "Tiempo promedio de espera",
        "meta": "≤ 8 minutos",
        "unidad": "minutos",
    },
    "cancelaciones": {
        "nombre": "Porcentaje de cancelaciones",
        "meta": "< 10 %",
        "unidad": "%",
    },
    "aprovechamiento": {
        "nombre": "Aprovechamiento de conductores",
        "meta": "≥ 50 %",
        "unidad": "%",
    },
    "sin_conductor": {
        "nombre": "Solicitudes sin conductor",
        "meta": "≤ 10 %",
        "unidad": "%",
    },
    "desviacion_tarifa": {
        "nombre": "Desviación absoluta de tarifa sugerida",
        "meta": "≤ 10 %",
        "unidad": "%",
    },
}


# Consultas sobre las tablas reales del esquema PostgreSQL.

CONSULTAS_SQL = {
    "viajes_completados": """
        SELECT
            100.0 * SUM(
                CASE WHEN s.estado = 'Completado'
                     THEN 1 ELSE 0 END
            ) / NULLIF(COUNT(*), 0) AS valor
        FROM solicitud s
        WHERE {condiciones}
    """,

    "espera_promedio": """
        SELECT
            AVG(s.minutos_espera) AS valor
        FROM solicitud s
        WHERE {condiciones}
          AND s.minutos_espera IS NOT NULL
    """,

    "cancelaciones": """
        SELECT
            100.0 * SUM(
                CASE
                    WHEN s.estado IN (
                        'Cancelado por pasajero',
                        'Cancelado por conductor'
                    )
                    THEN 1 ELSE 0
                END
            ) / NULLIF(
                SUM(
                    CASE WHEN s.id_conductor IS NOT NULL
                         THEN 1 ELSE 0 END
                ), 0
            ) AS valor
        FROM solicitud s
        WHERE {condiciones}
    """,

    "aprovechamiento": """
        SELECT
            100.0 * SUM(c.horas_en_viaje)
            / NULLIF(SUM(c.horas_conectado), 0) AS valor
        FROM conexion_semanal c
        INNER JOIN conductor d
            ON d.id_conductor = c.id_conductor
        WHERE {condiciones}
    """,

    "sin_conductor": """
        SELECT
            100.0 * SUM(
                CASE WHEN s.estado = 'Sin conductor'
                     THEN 1 ELSE 0 END
            ) / NULLIF(COUNT(*), 0) AS valor
        FROM solicitud s
        WHERE {condiciones}
    """,

    "desviacion_tarifa": """
        SELECT
            AVG(
                ABS(s.tarifa_acordada - s.tarifa_sugerida)
                * 100.0 / NULLIF(s.tarifa_sugerida, 0)
            ) AS valor
        FROM solicitud s
        WHERE {condiciones}
          AND s.tarifa_acordada IS NOT NULL
          AND s.tarifa_sugerida > 0
    """,
}


# -------------------------------------------------------------------
# Construcción de consultas con filtros
# -------------------------------------------------------------------

def construir_consulta(
    indicador,
    fecha_inicio=None,
    fecha_fin=None,
    zona=None,
):
    """Construye la consulta SQL y sus parámetros."""

    if indicador not in CONSULTAS_SQL:
        raise ValueError(f"Indicador desconocido: {indicador}")

    if indicador == "aprovechamiento":
        condiciones, parametros = construir_condiciones_sql(
            fecha_columna="c.semana",
            zona_columna="d.cod_zona_habitual",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            zona=zona,
            periodo_semanal=True,
        )
    else:
        condiciones, parametros = construir_condiciones_sql(
            fecha_columna="s.fecha_hora_solicitud",
            zona_columna="s.cod_zona_origen",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            zona=zona,
        )

    consulta = CONSULTAS_SQL[indicador].format(
        condiciones=condiciones
    )

    return consulta, parametros


# -------------------------------------------------------------------
# Ejecución de un indicador
# -------------------------------------------------------------------

def calcular_indicador(
    conn,
    indicador,
    fecha_inicio=None,
    fecha_fin=None,
    zona=None,
):
    """
    Ejecuta un indicador mediante una conexión existente
    a PostgreSQL y devuelve su valor y semáforo.
    """

    consulta, parametros = construir_consulta(
        indicador,
        fecha_inicio,
        fecha_fin,
        zona,
    )

    with conn.cursor() as cur:
        cur.execute(consulta, parametros)
        resultado = cur.fetchone()

    valor = resultado[0] if resultado else None

    # PostgreSQL puede devolver Decimal.
    # Convertimos el resultado a float para la interfaz.
    if valor is not None:
        valor = float(valor)
        color = obtener_semaforo(indicador, valor)
    else:
        # No inventar un cero cuando no existen datos.
        color = None

    return {
        "indicador": indicador,
        "nombre": INDICADORES[indicador]["nombre"],
        "valor": valor,
        "meta": INDICADORES[indicador]["meta"],
        "unidad": INDICADORES[indicador]["unidad"],
        "semaforo": color,
    }


# -------------------------------------------------------------------
# Ejecución de los seis indicadores
# -------------------------------------------------------------------

def calcular_todos(
    conn,
    fecha_inicio=None,
    fecha_fin=None,
    zona=None,
):
    """Calcula los seis indicadores con los mismos filtros."""

    resultados = {}

    for indicador in INDICADORES:
        resultados[indicador] = calcular_indicador(
            conn,
            indicador,
            fecha_inicio,
            fecha_fin,
            zona,
        )

    return resultados
