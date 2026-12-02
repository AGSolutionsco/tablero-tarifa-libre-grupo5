
"""Filtros reutilizables para el tablero de Tarifa Libre."""

import re
from datetime import date, datetime, timedelta


# ---------------------------------------------------------------------
# Configuración del periodo del proyecto
# ---------------------------------------------------------------------

FECHA_INICIO_PROYECTO = date(2025, 11, 1)

# La primera semana comienza antes del periodo declarado,
# pero contiene el 1 de noviembre y pertenece al proyecto.
PRIMERA_SEMANA_PROYECTO = date(2025, 10, 27)


# ---------------------------------------------------------------------
# Validación de fechas
# ---------------------------------------------------------------------

def convertir_fecha(valor, nombre="fecha"):
    """Convierte una fecha ISO o un objeto date/datetime a date."""

    if valor is None or valor == "":
        return None

    if isinstance(valor, datetime):
        return valor.date()

    if isinstance(valor, date):
        return valor

    try:
        return date.fromisoformat(str(valor).strip())
    except ValueError:
        raise ValueError(
            f"{nombre} debe tener formato YYYY-MM-DD."
        )


# ---------------------------------------------------------------------
# Validación de zonas
# ---------------------------------------------------------------------

def normalizar_zona(zona):
    """Convierte 'Todas' en None y normaliza códigos como z05."""

    if zona is None:
        return None

    valor = str(zona).strip()

    if valor.lower() in ("", "todas", "todos", "all"):
        return None

    valor = valor.upper()

    if not re.fullmatch(r"Z\d{2}", valor):
        raise ValueError(f"Código de zona inválido: {zona}")

    return valor


# ---------------------------------------------------------------------
# Preparación de filtros
# ---------------------------------------------------------------------

def normalizar_filtros(fecha_inicio=None, fecha_fin=None, zona=None):
    """Valida y devuelve los filtros en un formato uniforme."""

    inicio = convertir_fecha(fecha_inicio, "Fecha inicial")
    fin = convertir_fecha(fecha_fin, "Fecha final")
    zona_normalizada = normalizar_zona(zona)

    if inicio is not None and fin is not None and inicio > fin:
        raise ValueError(
            "La fecha inicial no puede ser posterior a la fecha final."
        )

    return {
        "fecha_inicio": inicio,
        "fecha_fin": fin,
        "zona": zona_normalizada,
    }


# ---------------------------------------------------------------------
# Seguridad de identificadores SQL
# ---------------------------------------------------------------------

def validar_columna_sql(columna):
    """
    Acepta nombres de columnas escritos en el código,
    opcionalmente precedidos por un alias.
    Ejemplo: s.fecha_hora_solicitud.

    No acepta valores introducidos por el usuario.
    """

    if not isinstance(columna, str):
        raise ValueError("Nombre de columna SQL inválido.")

    patron = r"[A-Za-z_][A-Za-z0-9_]*"
    partes = columna.split(".")

    if not partes or len(partes) > 2:
        raise ValueError("Nombre de columna SQL inválido.")

    if not all(re.fullmatch(patron, parte) for parte in partes):
        raise ValueError("Nombre de columna SQL inválido.")

    return columna


# ---------------------------------------------------------------------
# Construcción de condiciones SQL
# ---------------------------------------------------------------------

def construir_condiciones_sql(
    fecha_columna,
    zona_columna,
    fecha_inicio=None,
    fecha_fin=None,
    zona=None,
    periodo_semanal=False,
):
    """
    Construye condiciones SQL parametrizadas.

    periodo_semanal=False:
        Para solicitudes con fecha_hora_solicitud.

    periodo_semanal=True:
        Para conexiones semanales.

        Las semanas se atribuyen al periodo en el que comienzan.
        Excepción: la primera semana del proyecto comienza el
        27/10/2025 y pertenece al periodo que inicia el 01/11/2025.

    Devuelve:
        (condiciones_sql, parametros)
    """

    fecha_columna = validar_columna_sql(fecha_columna)
    zona_columna = validar_columna_sql(zona_columna)

    filtros = normalizar_filtros(
        fecha_inicio,
        fecha_fin,
        zona
    )

    condiciones = []
    parametros = []

    inicio = filtros["fecha_inicio"]
    fin = filtros["fecha_fin"]
    zona = filtros["zona"]

    # -------------------------------------------------------------
    # Filtro de periodo
    # -------------------------------------------------------------

    if inicio is not None:

        inicio_consulta = inicio

        if (
            periodo_semanal
            and inicio == FECHA_INICIO_PROYECTO
        ):
            # Incluir la primera semana que contiene el 01/11/2025.
            inicio_consulta = PRIMERA_SEMANA_PROYECTO

        condiciones.append(
            f"{fecha_columna} >= %s"
        )
        parametros.append(inicio_consulta)

    if fin is not None:

        # El límite final es exclusivo.
        # Esto permite incluir todos los registros del último día.
        condiciones.append(
            f"{fecha_columna} < %s"
        )
        parametros.append(fin + timedelta(days=1))

    # -------------------------------------------------------------
    # Filtro de zona
    # -------------------------------------------------------------

    if zona is not None:
        condiciones.append(
            f"{zona_columna} = %s"
        )
        parametros.append(zona)

    clausula = (
        " AND ".join(condiciones)
        if condiciones
        else "TRUE"
    )

    return clausula, tuple(parametros)
