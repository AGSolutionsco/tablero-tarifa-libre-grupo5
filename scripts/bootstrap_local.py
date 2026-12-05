"""Bootstrap local: usuarios + carga base + noviembre."""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import carga
from autenticacion import crear_usuario, generar_hash_clave, normalizar_correo
from lectura import detectar_tipo

# Credenciales solo desde .env (no hardcodear secretos en el repo).
ADMIN_CORREO = os.environ.get("ADMIN_CORREO", "admin@tarifalibre.local")
ADMIN_CLAVE = os.environ.get("ADMIN_CLAVE", "")
DOCENTE_CORREO = os.environ.get("DOCENTE_CORREO", "docente@uac.edu.co")
DOCENTE_CLAVE = os.environ.get("DOCENTE_CLAVE", "")
CONSULTA_CORREO = os.environ.get("CONSULTA_CORREO", "consulta@tarifalibre.local")
CONSULTA_CLAVE = os.environ.get("CONSULTA_CLAVE", "")


def upsert_usuario(conn, nombre, correo, clave, perfil):
    correo = normalizar_correo(correo)
    with conn.cursor() as cur:
        cur.execute("SELECT id_usuario FROM usuario WHERE LOWER(correo)=%s", (correo,))
        fila = cur.fetchone()
    if fila:
        clave_hash = generar_hash_clave(clave)
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE usuario
                   SET nombre=%s, clave_hash=%s, perfil=%s, activo=TRUE
                   WHERE id_usuario=%s""",
                (nombre, clave_hash, perfil, fila[0]),
            )
        conn.commit()
        print(f"actualizado {correo} ({perfil})")
        return int(fila[0])
    u = crear_usuario(conn, nombre, correo, clave, perfil)
    print(f"creado {u.correo} id={u.id_usuario} ({perfil})")
    return u.id_usuario


def reiniciar_datos(conn):
    """Vacía hechos y catálogos para recargar limpio (conserva usuarios)."""
    with conn.cursor() as cur:
        cur.execute(
            """
            TRUNCATE fila_rechazada, fila_ajustada, solicitud, conexion_semanal,
                     conductor, zona, archivo_carga RESTART IDENTITY CASCADE
            """
        )
    conn.commit()
    print("datos de negocio reiniciados (usuarios conservados)")


def main():
    carga.cargar_env()
    admin_clave = os.environ.get("ADMIN_CLAVE", "")
    docente_clave = os.environ.get("DOCENTE_CLAVE", "")
    consulta_clave = os.environ.get("CONSULTA_CLAVE", "")
    faltan = [
        n
        for n, v in [
            ("ADMIN_CLAVE", admin_clave),
            ("DOCENTE_CLAVE", docente_clave),
            ("CONSULTA_CLAVE", consulta_clave),
        ]
        if not v
    ]
    if faltan:
        raise SystemExit(
            "Faltan en .env: "
            + ", ".join(faltan)
            + ". Defínalas antes de ejecutar el bootstrap."
        )

    conn = carga.conectar()
    try:
        admin_id = upsert_usuario(
            conn,
            "Administrador local",
            os.environ.get("ADMIN_CORREO", "admin@tarifalibre.local"),
            admin_clave,
            "administrador",
        )
        upsert_usuario(
            conn,
            "docente",
            os.environ.get("DOCENTE_CORREO", "docente@uac.edu.co"),
            docente_clave,
            "administrador",
        )
        upsert_usuario(
            conn,
            "Consulta local",
            os.environ.get("CONSULTA_CORREO", "consulta@tarifalibre.local"),
            consulta_clave,
            "consulta",
        )
        reiniciar_datos(conn)

        archivos = [
            "datos_cliente/zonas.csv",
            "datos_cliente/conductores.xlsx",
            "datos_cliente/conexiones_conductores.xlsx",
            "datos_cliente/solicitudes_viaje.xlsx",
            "datos_cliente/Cliente3_solicitudes_viaje_noviembre.xlsx",
        ]
        for ruta in archivos:
            nombre = os.path.basename(ruta)
            tipo = detectar_tipo(nombre)
            if tipo is None:
                raise RuntimeError(f"No se reconoce el tipo de {nombre}")
            print(f"\n=== Cargando {nombre} ({tipo}) ===")
            r = carga.cargar(conn, ruta, nombre, tipo, id_usuario=admin_id)
            print(
                f"leidas={r['leidas']} cargadas={r['cargadas']} "
                f"rechazadas={r['rechazadas']}"
            )
            for motivo, n in r.get("motivos", []):
                print(f"  {n:6}  {motivo}")

        print("\nCuadre:")
        for nombre, le, ca, re_, ok in carga.cuadre(conn):
            print(f"  {'OK' if ok else 'FAIL'} {nombre}: {le} = {ca} + {re_}")

        with conn.cursor() as cur:
            cur.execute(
                """SELECT to_char(date_trunc('month', fecha_hora_solicitud), 'YYYY-MM') AS mes,
                          COUNT(*)
                   FROM solicitud
                   GROUP BY 1 ORDER BY 1"""
            )
            print("\nSolicitudes por mes:")
            for mes, n in cur.fetchall():
                print(f"  {mes}: {n}")
            cur.execute(
                """SELECT COUNT(*) FROM solicitud
                   WHERE fecha_hora_solicitud >= '2026-11-01'
                     AND fecha_hora_solicitud < '2026-12-01'"""
            )
            print("noviembre_2026:", cur.fetchone()[0])
    finally:
        conn.close()


if __name__ == "__main__":
    main()
