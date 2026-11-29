"""Revisión «en seco»: aplica las reglas de carga a los archivos del cliente
SIN usar PostgreSQL. Sirve para ver cuántas filas se cargarían y cuántas se
rechazarían, y para llenar el registro de carga y la tabla de problemas.

Uso:  python revisar_archivos.py datos_cliente
No modifica ningún archivo del cliente.
"""
import os
import sys

from lectura import leer_filas
from reglas import procesar

ARCHIVOS = [
    ("zonas", "zonas.csv"),
    ("conductores", "conductores.xlsx"),
    ("conexiones", "conexiones_conductores.xlsx"),
    ("solicitudes", "solicitudes_viaje.xlsx"),
]


def revisar(carpeta):
    zonas, conductores, resultados = set(), set(), {}
    for tipo, nombre in ARCHIVOS:
        ruta = os.path.join(carpeta, nombre)
        res = procesar(leer_filas(ruta, tipo, nombre), tipo,
                       zonas=zonas, conductores=conductores)
        if tipo == "zonas":
            zonas = {r["cod_zona"] for _, r in res.buenas}
        if tipo == "conductores":
            conductores = {r["id_conductor"] for _, r in res.buenas}
        resultados[nombre] = res
    return resultados


def imprimir(resultados):
    print(f"{'Archivo':32}{'Leídas':>9}{'Cargadas':>10}{'Rechaz.':>9}  Cuadra")
    for nombre, r in resultados.items():
        print(f"{nombre:32}{r.leidas:>9}{r.cargadas:>10}{r.rechazadas:>9}  "
              f"{'sí' if r.cuadra else 'NO'}")
    for nombre, r in resultados.items():
        print(f"\n== {nombre}: motivos de rechazo")
        for motivo, n in r.motivos().most_common():
            print(f"   {n:6}  {motivo}")
        print(f"== {nombre}: correcciones hechas por el programa")
        for (col, regla), n in sorted(r.reglas_aplicadas().items()):
            print(f"   {n:6}  {col}: {regla}")


if __name__ == "__main__":
    imprimir(revisar(sys.argv[1] if len(sys.argv) > 1 else "datos_cliente"))
