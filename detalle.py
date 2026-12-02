"""Consultas de detalle para las gráficas interactivas de Tarifa Libre.

Las funciones reciben una conexión PostgreSQL abierta y devuelven una lista
 de diccionarios lista para convertirse en filas de una tabla Dash.

Ejemplos:
    filas = obtener_detalle_por_zona(
        conn, "2026-10-01", "2026-10-31", "Z09"
    )

    filas = obtener_detalle_por_zona_hora(
        conn, "2026-10-01", "2026-10-31", "Z06", 21
    )

La fecha final se interpreta como inclusiva. Las consultas usan parámetros
para evitar insertar valores del usuario directamente en el SQL.
"""

from datetime import timedelta

from filtros import normalizar_filtros


SQL_DETALLE_POR_ZONA = """
    SELECT
        s.id_viaje,
        s.fecha_hora_solicitud,
        z.nombre AS zona_origen,
        zd.nombre AS zona_destino,
        s.estado,
        s.id_conductor,
        s.minutos_espera,
        s.tarifa_sugerida,
        s.tarifa_propuesta,
        s.tarifa_acordada
    FROM solicitud AS s
    INNER JOIN zona AS z
        ON s.cod_zona_origen = z.cod_zona
    INNER JOIN zona AS zd
        ON s.cod_zona_destino = zd.cod_zona
    WHERE s.fecha_hora_solicitud >= %s
      AND s.fecha_hora_solicitud < %s
      AND s.cod_zona_origen = %s
      AND s.estado = 'Sin conductor'
    ORDER BY s.fecha_hora_solicitud, s.id_viaje
"""


SQL_DETALLE_POR_ZONA_HORA = """
    SELECT
        s.id_viaje,
        s.fecha_hora_solicitud,
        z.nombre AS zona_origen,
        zd.nombre AS zona_destino,
        s.estado,
        s.id_conductor,
        s.minutos_espera,
        s.tarifa_sugerida,
        s.tarifa_propuesta,
        s.tarifa_acordada
    FROM solicitud AS s
    INNER JOIN zona AS z
        ON s.cod_zona_origen = z.cod_zona
    INNER JOIN zona AS zd
        ON s.cod_zona_destino = zd.cod_zona
    WHERE s.fecha_hora_solicitud >= %s
      AND s.fecha_hora_solicitud < %s
      AND s.cod_zona_origen = %s
      AND EXTRACT(HOUR FROM s.fecha_hora_solicitud) = %s
    ORDER BY s.fecha_hora_solicitud, s.id_viaje
"""


COLUMNAS_DETALLE = (
    "id_viaje",
    "fecha_hora_solicitud",
    "zona_origen",
    "zona_destino",
    "estado",
    "id_conductor",
    "minutos_espera",
    "tarifa_sugerida",
    "tarifa_propuesta",
    "tarifa_acordada",
)


def _validar_periodo_y_zona(fecha_inicio, fecha_fin, zona):
    """Valida el periodo y exige una zona concreta para consultar el detalle."""
    filtros = normalizar_filtros(fecha_inicio, fecha_fin, zona)
    inicio = filtros["fecha_inicio"]
    fin = filtros["fecha_fin"]
    zona_normalizada = filtros["zona"]

    if inicio is None or fin is None:
        raise ValueError("Debe indicar una fecha inicial y una fecha final.")

    if inicio > fin:
        raise ValueError("La fecha inicial no puede ser posterior a la fecha final.")

    if zona_normalizada is None:
        raise ValueError("Debe seleccionar una zona concreta para consultar el detalle.")

    # El límite superior es exclusivo, pero el usuario selecciona una fecha final inclusiva.
    fin_exclusivo = fin + timedelta(days=1)
    return inicio, fin_exclusivo, zona_normalizada


def _filas_como_diccionarios(cursor):
    """Convierte las filas estándar de psycopg2 en diccionarios."""
    descripcion = cursor.description or ()
    nombres = [
        columna.name if hasattr(columna, "name") else columna[0]
        for columna in descripcion
    ]

    filas = cursor.fetchall()
    resultado = []

    for fila in filas:
        if isinstance(fila, dict):
            resultado.append(dict(fila))
        else:
            resultado.append(dict(zip(nombres, fila)))

    return resultado


def obtener_detalle_por_zona(conn, fecha_inicio, fecha_fin, zona):
    """Devuelve las solicitudes sin conductor de una zona y periodo.

    Args:
        conn: conexión abierta de psycopg2.
        fecha_inicio: fecha inicial ISO (incluida) o date.
        fecha_fin: fecha final ISO (incluida) o date.
        zona: código de zona, por ejemplo Z09.

    Returns:
        Lista de diccionarios con los datos de cada solicitud sin conductor.
    """
    inicio, fin_exclusivo, zona_normalizada = _validar_periodo_y_zona(
        fecha_inicio, fecha_fin, zona
    )

    with conn.cursor() as cur:
        cur.execute(
            SQL_DETALLE_POR_ZONA,
            (inicio, fin_exclusivo, zona_normalizada),
        )
        return _filas_como_diccionarios(cur)


def obtener_detalle_por_zona_hora(conn, fecha_inicio, fecha_fin, zona, hora):
    """Devuelve todas las solicitudes de una zona y hora durante un periodo.

    Incluye todos los estados para que el detalle permita comprobar tanto
    el numerador (sin conductor) como el denominador (solicitudes totales)
    de la celda del mapa de calor.

    Args:
        conn: conexión abierta de psycopg2.
        fecha_inicio: fecha inicial ISO (incluida) o date.
        fecha_fin: fecha final ISO (incluida) o date.
        zona: código de zona, por ejemplo Z06.
        hora: hora entera en formato 24 horas, entre 0 y 23.

    Returns:
        Lista de diccionarios con todas las solicitudes de esa zona y hora.
    """
    if isinstance(hora, bool) or not isinstance(hora, int) or not 0 <= hora <= 23:
        raise ValueError("La hora debe ser un número entero entre 0 y 23.")

    inicio, fin_exclusivo, zona_normalizada = _validar_periodo_y_zona(
        fecha_inicio, fecha_fin, zona
    )

    with conn.cursor() as cur:
        cur.execute(
            SQL_DETALLE_POR_ZONA_HORA,
            (inicio, fin_exclusivo, zona_normalizada, hora),
        )
        return _filas_como_diccionarios(cur)
