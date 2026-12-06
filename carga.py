"""Carga de los archivos del cliente a PostgreSQL.

Qué hace, en orden:
  1. lee el archivo (lectura.py) y revisa cada fila (reglas.py);
  2. inserta las filas buenas, registra el archivo en archivo_carga y cada fila
     rechazada en fila_rechazada (con su número de fila y su motivo);
  3. guarda en fila_ajustada cada valor que una regla corrigió;
  4. comprueba que leídas = cargadas + rechazadas y que lo insertado coincide con
     lo contado. Todo ocurre en UNA transacción: si algo falla no queda nada a medias.

Orden obligatorio de carga: zonas -> conductores -> conexiones y solicitudes
(las últimas apuntan a conductores y zonas ya cargados).

Uso desde la terminal:
    python carga.py datos_cliente/zonas.csv datos_cliente/conductores.xlsx \
                    datos_cliente/conexiones_conductores.xlsx datos_cliente/solicitudes_viaje.xlsx
Las contraseñas se leen del archivo .env (que NO se sube a GitHub).
"""
import os
import sys

from lectura import ErrorArchivo, detectar_tipo, leer_filas
from reglas import TIPOS, procesar

NECESITA_ZONAS = {"conductores", "solicitudes"}
NECESITA_CONDUCTORES = {"conexiones", "solicitudes"}


# --------------------------------------------------------------------------
# Conexión
# --------------------------------------------------------------------------
def cargar_env(ruta=".env"):
    """Lee KEY=valor de .env sin librerías extra (no pisa variables ya definidas)."""
    if not os.path.exists(ruta):
        return
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                k, v = linea.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def conectar():
    import psycopg2
    cargar_env()
    url = os.environ.get("DATABASE_URL")
    if url:
        return psycopg2.connect(url)
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )


# --------------------------------------------------------------------------
# Carga de un archivo
# --------------------------------------------------------------------------
def _columna(cur, sql):
    cur.execute(sql)
    return {fila[0] for fila in cur.fetchall()}


def cargar(conn, origen, nombre_archivo, tipo, id_usuario=None):
    """Carga un archivo y devuelve el reporte. `origen` es una ruta o bytes."""
    from psycopg2.extras import execute_values

    cfg = TIPOS[tipo]
    try:
        filas = leer_filas(origen, tipo, nombre_archivo)
        with conn.cursor() as cur:
            zonas = _columna(cur, "SELECT cod_zona FROM zona") if tipo in NECESITA_ZONAS else set()
            conductores = (_columna(cur, "SELECT id_conductor FROM conductor")
                           if tipo in NECESITA_CONDUCTORES else set())
            if tipo in NECESITA_ZONAS and not zonas:
                raise ErrorArchivo("Primero cargue zonas.csv: no hay zonas en la base.")
            if tipo in NECESITA_CONDUCTORES and not conductores:
                raise ErrorArchivo("Primero cargue conductores.xlsx: no hay conductores en la base.")

            cur.execute(f"SELECT {', '.join(cfg['clave'])} FROM {cfg['tabla']}")
            existentes = {tuple(f) for f in cur.fetchall()}

            res = procesar(filas, tipo, zonas, conductores, existentes)
            if not res.cuadra:   # defensa: nunca debería pasar
                raise RuntimeError("La carga perdió filas: leídas ≠ cargadas + rechazadas")

            cur.execute(
                "INSERT INTO archivo_carga (nombre_archivo, tipo_archivo, id_usuario, "
                "filas_leidas, filas_cargadas, filas_rechazadas) "
                "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id_carga, fecha_carga",
                (nombre_archivo, tipo, id_usuario, res.leidas, res.cargadas, res.rechazadas))
            id_carga, fecha = cur.fetchone()

            if res.buenas:
                columnas = cfg["db"] + ["id_carga"]
                valores = [tuple(reg[c] for c in cfg["db"]) + (id_carga,)
                           for _, reg in res.buenas]
                execute_values(cur, f"INSERT INTO {cfg['tabla']} ({', '.join(columnas)}) VALUES %s",
                               valores, page_size=5000)
            if res.rechazos:
                execute_values(
                    cur,
                    "INSERT INTO fila_rechazada (id_carga, numero_fila, columna, valor_original, motivo) VALUES %s",
                    [(id_carga, n, col, None if v is None else str(v)[:2000], motivo)
                     for n, col, v, motivo in res.rechazos], page_size=5000)
            if res.ajustes:
                execute_values(
                    cur,
                    "INSERT INTO fila_ajustada (id_carga, numero_fila, columna, valor_original, valor_final, regla) VALUES %s",
                    [(id_carga, n, col, None if o is None else str(o)[:2000],
                      None if fin is None else str(fin), regla)
                     for n, col, o, fin, regla in res.ajustes], page_size=5000)

            # Comprobación: lo que quedó en la base es lo que el programa contó.
            cur.execute(f"SELECT COUNT(*) FROM {cfg['tabla']} WHERE id_carga = %s", (id_carga,))
            if cur.fetchone()[0] != res.cargadas:
                raise RuntimeError("Lo insertado no coincide con las filas cargadas")
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return {
        "id_carga": id_carga, "archivo": nombre_archivo, "tipo": tipo, "fecha": fecha,
        "leidas": res.leidas, "cargadas": res.cargadas, "rechazadas": res.rechazadas,
        "motivos": res.motivos().most_common(),
        "ajustes": sorted(res.reglas_aplicadas().items()),
    }


# --------------------------------------------------------------------------
# Consultas para la pantalla y para comprobar
# --------------------------------------------------------------------------
def listar_archivos(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT id_carga, nombre_archivo, fecha_carga, filas_leidas, "
                    "filas_cargadas, filas_rechazadas FROM archivo_carga ORDER BY id_carga")
        return cur.fetchall()


def motivos_de_archivo(conn, id_carga):
    with conn.cursor() as cur:
        cur.execute("SELECT motivo, COUNT(*) FROM fila_rechazada WHERE id_carga = %s "
                    "GROUP BY motivo ORDER BY COUNT(*) DESC, motivo", (id_carga,))
        return cur.fetchall()


def filas_rechazadas(conn, id_carga, limite=20):
    with conn.cursor() as cur:
        cur.execute("SELECT numero_fila, columna, valor_original, motivo FROM fila_rechazada "
                    "WHERE id_carga = %s ORDER BY numero_fila LIMIT %s", (id_carga, limite))
        return cur.fetchall()


def cuadre(conn):
    """Por archivo: leídas, cargadas, rechazadas y si cuadra (también contra las tablas)."""
    with conn.cursor() as cur:
        cur.execute("SELECT id_carga, nombre_archivo, tipo_archivo, filas_leidas, "
                    "filas_cargadas, filas_rechazadas FROM archivo_carga ORDER BY id_carga")
        salida = []
        for id_carga, nombre, tipo, le, ca, re_ in cur.fetchall():
            cur.execute(f"SELECT COUNT(*) FROM {TIPOS[tipo]['tabla']} WHERE id_carga = %s", (id_carga,))
            en_tabla = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM fila_rechazada WHERE id_carga = %s", (id_carga,))
            en_rechazos = cur.fetchone()[0]
            salida.append((nombre, le, ca, re_, le == ca + re_ and en_tabla == ca and en_rechazos == re_))
        return salida


# --------------------------------------------------------------------------
# Terminal
# --------------------------------------------------------------------------
def main(rutas):
    trabajos = []
    for ruta in rutas:
        nombre = os.path.basename(ruta)
        tipo = detectar_tipo(nombre)
        if tipo is None:
            sys.exit(f"No se reconoce el tipo de «{nombre}».")
        trabajos.append((TIPOS[tipo]["orden"], ruta, nombre, tipo))
    conn = conectar()
    try:
        for _, ruta, nombre, tipo in sorted(trabajos):
            r = cargar(conn, ruta, nombre, tipo)
            print(f"{nombre}: leídas {r['leidas']} · cargadas {r['cargadas']} · rechazadas {r['rechazadas']}")
            for motivo, n in r["motivos"]:
                print(f"    {n:6}  {motivo}")
        print()
        for nombre, le, ca, re_, ok in cuadre(conn):
            print(f"{'OK ' if ok else 'NO CUADRA'} {nombre}: {le} = {ca} + {re_}")
    finally:
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
