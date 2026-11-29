"""Lectura de los archivos del cliente (Excel y CSV con punto y coma).

El encabezado no siempre está en la fila 1 (solicitudes_viaje.xlsx lo trae en la
fila 5), así que se busca la fila donde aparecen todas las columnas esperadas.
Las filas anteriores al encabezado no son datos y no cuentan como «leídas».
El número de fila que se devuelve es el del archivo original (el que se ve en
Excel), para que cada rechazo se pueda ubicar a simple vista.
"""
import io

import pandas as pd

from reglas import TIPOS, es_vacio


class ErrorArchivo(Exception):
    """El archivo no se puede leer o no es del tipo elegido."""


def detectar_tipo(nombre):
    n = nombre.lower()
    if "conexion" in n:          # antes que «conductores»: conexiones_conductores
        return "conexiones"
    if "solicitud" in n:
        return "solicitudes"
    if "conductor" in n:
        return "conductores"
    if "zona" in n:
        return "zonas"
    return None


def leer_filas(origen, tipo, nombre=None):
    """Devuelve una lista de (numero_fila, dict columna->valor)."""
    if tipo not in TIPOS:
        raise ErrorArchivo(f"Tipo de archivo desconocido: {tipo}")
    nombre = nombre or str(origen)
    if isinstance(origen, (bytes, bytearray)):
        origen = io.BytesIO(origen)
    esperadas = TIPOS[tipo]["origen"]
    try:
        if nombre.lower().endswith(".csv"):
            crudo = pd.read_csv(origen, sep=";", encoding="utf-8-sig", header=None,
                                dtype=object, keep_default_na=False,
                                skip_blank_lines=False)
        else:
            crudo = pd.read_excel(origen, header=None, dtype=object)
    except Exception as e:  # archivo dañado, formato que no es
        raise ErrorArchivo(f"No se pudo abrir «{nombre}»: {e}")

    cabecera = None
    for i in range(min(len(crudo), 30)):
        nombres = ["" if es_vacio(x) else str(x).strip() for x in crudo.iloc[i]]
        if set(esperadas) <= set(nombres):
            cabecera, columnas = i, nombres
            break
    if cabecera is None:
        raise ErrorArchivo(
            f"No se encontró el encabezado esperado ({', '.join(esperadas)}) en «{nombre}». "
            "¿Eligió el tipo de archivo correcto?")

    filas = []
    datos = crudo.iloc[cabecera + 1:]
    primera = cabecera + 2          # fila de Excel de la primera fila de datos
    for k, tupla in enumerate(datos.itertuples(index=False, name=None)):
        fila = {c: (None if es_vacio(v) else v)
                for c, v in zip(columnas, tupla) if c in esperadas}
        filas.append((primera + k, fila))
    return filas
