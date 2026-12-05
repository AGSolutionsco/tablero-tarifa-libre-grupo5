"""Pruebas automáticas de la carga (se ejecutan con:  pytest -q).
No necesitan PostgreSQL ni los archivos reales del cliente."""
import os
import sys
import tempfile
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from openpyxl import Workbook

from lectura import ErrorArchivo, leer_filas
from reglas import ESTADOS, TIPOS, Rechazo, leer_catalogo, leer_numero, procesar

ZONAS = {"Z01", "Z05"}
CONDUCTORES = {"CD0001", "CD0002"}


def solicitud(**cambios):
    base = {
        "id_viaje": "V0000001", "fecha_hora_solicitud": datetime(2026, 3, 4, 10, 30),
        "zona_origen": "Z01", "zona_destino": "Z05", "km_estimados": 5.0,
        "tarifa_sugerida": 10000, "tarifa_propuesta": 9000, "ofertas_recibidas": 2,
        "tarifa_acordada": 9500, "id_conductor": "CD0001", "minutos_espera": 4.0,
        "estado": "Completado", "calificacion": 5,
    }
    base.update(cambios)
    return base


def cargar(filas):
    return procesar(list(enumerate(filas, start=2)), "solicitudes",
                    zonas=ZONAS, conductores=CONDUCTORES)


# 1 -- la prueba que pide la guía: una fila sin fecha se rechaza
def test_fila_sin_fecha_se_rechaza():
    r = cargar([solicitud(fecha_hora_solicitud=None)])
    assert r.cargadas == 0 and r.rechazadas == 1
    assert r.rechazos[0][3] == "fecha_hora_solicitud vacía"


# 2 -- fecha escrita dd/mm/aaaa se corrige (no se rechaza)
def test_fecha_en_texto_se_corrige():
    r = cargar([solicitud(fecha_hora_solicitud="18/12/2025")])
    assert r.cargadas == 1
    assert r.buenas[0][1]["fecha_hora_solicitud"] == datetime(2025, 12, 18)
    assert r.ajustes  # quedó registrada la corrección


# 3 -- fecha fuera del periodo se rechaza
def test_fecha_fuera_del_periodo_se_rechaza():
    r = cargar([solicitud(fecha_hora_solicitud=datetime(2025, 3, 11))])
    assert r.rechazos[0][3] == "fecha_hora_solicitud fuera del periodo"


# 4 -- números: coma decimal se corrige; «-» y negativos se rechazan
def test_numeros_texto_y_negativos():
    aj = []
    assert leer_numero("26,1", "horas_conectado", aj) == 26.1
    assert leer_numero("13.900,0", "tarifa_propuesta", aj) == 13900.0
    with pytest.raises(Rechazo):
        leer_numero("-", "tarifa_propuesta", [])
    with pytest.raises(Rechazo) as e:
        leer_numero(-5, "tarifa_propuesta", [], minimo=0)
    assert e.value.motivo == "tarifa_propuesta negativo"


# 5 -- las grafías de estado se unifican sin mayúsculas, espacios ni tildes
@pytest.mark.parametrize("escrito", [" Completado", "COMPLETADO", "completado ", "Completádo"])
def test_estado_con_grafias_distintas(escrito):
    assert leer_catalogo(escrito, "estado", ESTADOS, []) == "Completado"
    r = cargar([solicitud(estado=escrito)])
    assert r.buenas[0][1]["estado"] == "Completado"


# 6 -- zona: «z05» se corrige, «Z13» (no existe) se rechaza
def test_zona_minuscula_se_corrige_e_inexistente_se_rechaza():
    r = cargar([solicitud(id_viaje="V1", zona_origen="z05"),
                solicitud(id_viaje="V2", zona_origen="Z13")])
    assert r.cargadas == 1 and r.buenas[0][1]["cod_zona_origen"] == "Z05"
    assert r.rechazos[0][3] == "zona_origen inexistente"


# 7 -- filas repetidas: se conserva la primera y leídas = cargadas + rechazadas
def test_fila_duplicada_y_cuadre():
    filas = [solicitud(), solicitud(), solicitud(id_viaje="V0000002"),
             solicitud(id_viaje="V0000003", tarifa_propuesta=-1)]
    r = cargar(filas)
    assert r.leidas == 4
    assert r.cargadas == 2
    assert r.motivos() == {"Fila duplicada": 1, "tarifa_propuesta negativo": 1}
    assert r.leidas == r.cargadas + r.rechazadas
    assert r.cuadra


# 8 -- «sin conductor»: conductor, espera y calificación vacíos son válidos
def test_viaje_sin_conductor_no_se_rechaza():
    r = cargar([solicitud(estado="SIN CONDUCTOR", id_conductor=None, minutos_espera=None,
                          tarifa_acordada=None, calificacion=None, ofertas_recibidas=0)])
    assert r.cargadas == 1 and r.buenas[0][1]["id_conductor"] is None


def test_id_viaje_se_califica_con_el_anio():
    """El mismo código de viaje en 2025 y 2026 no se pisan entre sí."""
    r = cargar([
        solicitud(id_viaje="V0001461", fecha_hora_solicitud=datetime(2025, 11, 7, 10, 0)),
        solicitud(id_viaje="V0001461", fecha_hora_solicitud=datetime(2026, 11, 7, 18, 0)),
    ])
    assert r.cargadas == 2
    assert r.buenas[0][1]["id_viaje"] == "V0001461-2025"
    assert r.buenas[1][1]["id_viaje"] == "V0001461-2026"
    assert any(a[1] == "id_viaje" for a in r.ajustes)


# 9 -- conductor que no existe se rechaza
def test_conductor_inexistente_se_rechaza():
    r = cargar([solicitud(id_conductor="CD9999")])
    assert r.rechazos[0][3] == "id_conductor inexistente"


# 10 -- conexiones: SUBTOTAL, negativas y más de 168 h se rechazan
def test_conexiones():
    base = {"semana": datetime(2026, 5, 11), "id_conductor": "CD0001",
            "horas_conectado": 20.0, "horas_en_viaje": 10.0}
    filas = [base,
             dict(base, semana="SUBTOTAL", id_conductor=None),
             dict(base, id_conductor="CD0002", horas_conectado=-17.3),
             dict(base, id_conductor="CD0002", semana=datetime(2026, 5, 18), horas_conectado=81557),
             dict(base, id_conductor="CD0002", semana="12/05/2026", horas_conectado="21,5")]
    r = procesar(list(enumerate(filas, start=2)), "conexiones", conductores=CONDUCTORES)
    assert r.cargadas == 2 and r.rechazadas == 3 and r.cuadra
    assert set(r.motivos()) == {"Fila SUBTOTAL", "horas_conectado negativo",
                                "horas_conectado mayor a 168"}


# 11 -- el encabezado puede estar en la fila 5 (como solicitudes_viaje.xlsx)
def test_encabezado_en_fila_5():
    wb = Workbook()
    ws = wb.active
    ws["A1"] = "TARIFA LIBRE - REPORTE"
    ws["A2"] = "Generado por el sistema"
    ws["A5"], ws["B5"], ws["C5"] = TIPOS["zonas"]["origen"]
    ws["A6"], ws["B6"], ws["C6"] = "Z01", "Centro", "Barranquilla"
    ws["A7"], ws["B7"], ws["C7"] = "Z02", "El Prado", "Barranquilla"
    with tempfile.TemporaryDirectory() as d:
        ruta = os.path.join(d, "zonas_raro.xlsx")
        wb.save(ruta)
        filas = leer_filas(ruta, "zonas")
    assert [n for n, _ in filas] == [6, 7]   # fila real de Excel
    assert filas[0][1]["cod_zona"] == "Z01"


# 12 -- un archivo del tipo equivocado avisa en lugar de cargar basura
def test_archivo_del_tipo_equivocado_avisa():
    wb = Workbook()
    wb.active.append(["a", "b"])
    with tempfile.TemporaryDirectory() as d:
        ruta = os.path.join(d, "x.xlsx")
        wb.save(ruta)
        with pytest.raises(ErrorArchivo):
            leer_filas(ruta, "solicitudes")
