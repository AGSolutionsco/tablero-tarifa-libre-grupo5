"""Reglas de revisión de los archivos de Tarifa Libre.

Este módulo NO toca la base de datos: recibe filas ya leídas y decide, para cada
una, si queda «cargada» (con el valor corregido si hubo una regla) o «rechazada
con motivo». Así las reglas se pueden probar solas.

Regla general del grupo:
  * se CORRIGE solo lo que no deja duda (el mismo dato escrito en otro formato);
  * se RECHAZA lo que obligaría a inventar un valor.
De cada fila rechazada se guarda el PRIMER problema encontrado.
"""
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime

# Periodo de carga: noviembre de 2025 a noviembre de 2026.
# Se amplió hasta noviembre de 2026 para admitir el archivo de cierre del Momento 4
# sin editar el Excel a mano.
PERIODO_DESDE = datetime(2025, 11, 1)
PERIODO_HASTA = datetime(2026, 11, 30, 23, 59, 59)
# Las semanas del archivo empiezan el lunes. La del 27/10/2025 contiene el 1 de
# noviembre, así que pertenece al periodo.
SEMANA_DESDE = datetime(2025, 10, 27)
SEMANA_HASTA = PERIODO_HASTA

ESTADOS = {
    "completado": "Completado",
    "sin conductor": "Sin conductor",
    "cancelado por pasajero": "Cancelado por pasajero",
    "cancelado por conductor": "Cancelado por conductor",
}
VEHICULOS = {"carro": "Carro", "moto": "Moto"}

# Para cada tipo de archivo: tabla destino, columnas del archivo, columnas de la
# tabla y llave que identifica una fila (sirve para detectar repetidas).
TIPOS = {
    "zonas": {
        "tabla": "zona",
        "origen": ["cod_zona", "zona", "municipio"],
        "db": ["cod_zona", "nombre", "municipio"],
        "clave": ("cod_zona",),
        "orden": 1,
    },
    "conductores": {
        "tabla": "conductor",
        "origen": ["id_conductor", "fecha_registro", "tipo_vehiculo",
                   "modelo_vehiculo", "zona_habitual"],
        "db": ["id_conductor", "fecha_registro", "tipo_vehiculo",
               "modelo_vehiculo", "cod_zona_habitual"],
        "clave": ("id_conductor",),
        "orden": 2,
    },
    "conexiones": {
        "tabla": "conexion_semanal",
        "origen": ["semana", "id_conductor", "horas_conectado", "horas_en_viaje"],
        "db": ["semana", "id_conductor", "horas_conectado", "horas_en_viaje"],
        "clave": ("semana", "id_conductor"),
        "orden": 3,
    },
    "solicitudes": {
        "tabla": "solicitud",
        "origen": ["id_viaje", "fecha_hora_solicitud", "zona_origen", "zona_destino",
                   "km_estimados", "tarifa_sugerida", "tarifa_propuesta",
                   "ofertas_recibidas", "tarifa_acordada", "id_conductor",
                   "minutos_espera", "estado", "calificacion"],
        "db": ["id_viaje", "fecha_hora_solicitud", "cod_zona_origen",
               "cod_zona_destino", "km_estimados", "tarifa_sugerida",
               "tarifa_propuesta", "ofertas_recibidas", "tarifa_acordada",
               "id_conductor", "minutos_espera", "estado", "calificacion"],
        "clave": ("id_viaje",),
        "orden": 4,
    },
}


class Rechazo(Exception):
    """La fila no pasa la revisión. Lleva el motivo, la columna y el valor."""

    def __init__(self, motivo, columna=None, valor=None):
        super().__init__(motivo)
        self.motivo = motivo
        self.columna = columna
        self.valor = valor


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def es_vacio(valor):
    if valor is None:
        return True
    if isinstance(valor, float) and math.isnan(valor):
        return True
    return isinstance(valor, str) and valor.strip() == ""


def normalizar(valor):
    """Minúsculas, sin tildes y sin espacios sobrantes."""
    t = unicodedata.normalize("NFKD", str(valor))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t).strip().lower()


_MILES = re.compile(r"^-?\d{1,3}(\.\d{3})+(,\d+)?$")   # 13.900,0
_COMA = re.compile(r"^-?\d+,\d+$")                      # 26,1
_PLANO = re.compile(r"^-?\d+(\.\d+)?$")                 # 26.1


def leer_numero(valor, columna, aj, minimo=None, maximo=None,
                minimo_estricto=False, entero=False):
    """Devuelve un número o rechaza la fila diciendo por qué.

    Corrige: números escritos como texto con coma decimal o punto de miles.
    Rechaza: vacío, «-», «N/A», texto, negativos y valores fuera de rango.
    """
    if es_vacio(valor):
        raise Rechazo(f"{columna} vacío", columna, valor)
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        n = float(valor)
    else:
        t = str(valor).strip()
        if _MILES.match(t):
            n = float(t.replace(".", "").replace(",", "."))
        elif _COMA.match(t):
            n = float(t.replace(",", "."))
        elif _PLANO.match(t):
            n = float(t)
        else:
            raise Rechazo(f"{columna} no es un número", columna, valor)
        aj.append((columna, valor, n, "Número escrito como texto"))
    if minimo is not None and (n < minimo or (minimo_estricto and n == minimo)):
        raise Rechazo(f"{columna} negativo" if n < 0 else f"{columna} fuera de rango",
                      columna, valor)
    if maximo is not None and n > maximo:
        raise Rechazo(f"{columna} mayor a {maximo:g}", columna, valor)
    if entero and n != int(n):
        raise Rechazo(f"{columna} no es entero", columna, valor)
    return n


_FECHA_DMY = re.compile(
    r"^(\d{1,2})/(\d{1,2})/(\d{4})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?$")
_FECHA_ISO = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?$")


def leer_fecha(valor, columna, aj, desde, hasta):
    """Devuelve un datetime dentro del periodo o rechaza la fila.

    Corrige: fechas escritas como texto dd/mm/aaaa (o aaaa-mm-dd).
    Rechaza: vacía, «SUBTOTAL», texto que no es fecha y fechas fuera del periodo.
    """
    if es_vacio(valor):
        raise Rechazo(f"{columna} vacía", columna, valor)
    if isinstance(valor, datetime):
        f = datetime(valor.year, valor.month, valor.day,
                     valor.hour, valor.minute, valor.second)
    elif isinstance(valor, date):
        f = datetime(valor.year, valor.month, valor.day)
    else:
        t = str(valor).strip()
        if normalizar(t).startswith("subtotal"):
            raise Rechazo("Fila SUBTOTAL", columna, valor)
        m = _FECHA_DMY.match(t)
        if m:
            d, mes, a, h, mi, s = m.groups()
        else:
            m = _FECHA_ISO.match(t)
            if not m:
                raise Rechazo(f"{columna} no es una fecha", columna, valor)
            a, mes, d, h, mi, s = m.groups()
        try:
            f = datetime(int(a), int(mes), int(d), int(h or 0), int(mi or 0), int(s or 0))
        except ValueError:
            raise Rechazo(f"{columna} no es una fecha", columna, valor)
        aj.append((columna, valor, f.isoformat(sep=" "), "Fecha escrita como texto"))
    if f < desde or f > hasta:
        raise Rechazo(f"{columna} fuera del periodo", columna, valor)
    return f


def leer_catalogo(valor, columna, catalogo, aj):
    """Compara sin mayúsculas, espacios ni tildes contra un catálogo cerrado."""
    if es_vacio(valor):
        raise Rechazo(f"{columna} vacío", columna, valor)
    canonico = catalogo.get(normalizar(valor))
    if canonico is None:
        raise Rechazo(f"{columna} no reconocido", columna, valor)
    if canonico != valor:
        aj.append((columna, valor, canonico, "Texto escrito distinto del catálogo"))
    return canonico


def leer_zona(valor, columna, zonas, aj):
    """El código debe existir en zonas.csv. «z05» se corrige a «Z05»."""
    if es_vacio(valor):
        raise Rechazo(f"{columna} vacía", columna, valor)
    t = str(valor).strip().upper()
    if t not in zonas:
        raise Rechazo(f"{columna} inexistente", columna, valor)
    if t != valor:
        aj.append((columna, valor, t, "Código de zona en minúscula o con espacios"))
    return t


def leer_id(valor, columna, patron, aj):
    if es_vacio(valor):
        raise Rechazo(f"{columna} vacío", columna, valor)
    t = str(valor).strip().upper()
    if not re.match(patron, t):
        raise Rechazo(f"{columna} con formato inválido", columna, valor)
    if t != valor:
        aj.append((columna, valor, t, "Identificador con espacios o minúsculas"))
    return t


def _opcional(leer, valor, columna, aj, *args, **kw):
    """Columna que admite vacío: vacío -> None; valor presente -> se valida."""
    if es_vacio(valor):
        return None
    return leer(valor, columna, aj, *args, **kw)


# --------------------------------------------------------------------------
# Validadores por archivo. Cada uno recibe la fila (dict) y la lista `aj` donde
# anota las correcciones; devuelve un dict listo para insertar o lanza Rechazo.
# --------------------------------------------------------------------------
def validador_zona():
    def validar(fila, aj):
        cod = leer_id(fila["cod_zona"], "cod_zona", r"^Z\d{2}$", aj)
        for c in ("zona", "municipio"):
            if es_vacio(fila[c]):
                raise Rechazo(f"{c} vacío", c, fila[c])
        return {"cod_zona": cod, "nombre": str(fila["zona"]).strip(),
                "municipio": str(fila["municipio"]).strip()}
    return validar


def validador_conductor(zonas):
    def validar(fila, aj):
        idc = leer_id(fila["id_conductor"], "id_conductor", r"^CD\d{4}$", aj)
        tipo = leer_catalogo(fila["tipo_vehiculo"], "tipo_vehiculo", VEHICULOS, aj)
        zona = leer_zona(fila["zona_habitual"], "zona_habitual", zonas, aj)

        # fecha_registro y modelo_vehiculo no entran en ningún indicador. Si no se
        # pueden leer se guardan vacíos (y se anota): rechazar al conductor haría
        # caer en cadena sus solicitudes y sus conexiones.
        fecha = None
        if not es_vacio(fila["fecha_registro"]):
            try:
                fecha = leer_fecha(fila["fecha_registro"], "fecha_registro", aj,
                                   datetime(1990, 1, 1), datetime(2026, 12, 31)).date()
            except Rechazo:
                aj.append(("fecha_registro", fila["fecha_registro"], None,
                           "Fecha no válida: se guarda vacía"))
        modelo = None
        if not es_vacio(fila["modelo_vehiculo"]):
            local = []
            try:
                n = leer_numero(fila["modelo_vehiculo"], "modelo_vehiculo", local)
                if n != int(n) or not 1980 <= n <= 2027:
                    raise Rechazo("modelo fuera de rango")
                modelo = int(n)
                aj.extend(local)
            except Rechazo:
                aj.append(("modelo_vehiculo", fila["modelo_vehiculo"], None,
                           "Modelo no interpretable: se guarda vacío"))
        return {"id_conductor": idc, "fecha_registro": fecha, "tipo_vehiculo": tipo,
                "modelo_vehiculo": modelo, "cod_zona_habitual": zona}
    return validar


def validador_conexion(conductores):
    def validar(fila, aj):
        semana = leer_fecha(fila["semana"], "semana", aj, SEMANA_DESDE, SEMANA_HASTA).date()
        idc = leer_id(fila["id_conductor"], "id_conductor", r"^CD\d{4}$", aj)
        if idc not in conductores:
            raise Rechazo("id_conductor inexistente", "id_conductor", fila["id_conductor"])
        hc = leer_numero(fila["horas_conectado"], "horas_conectado", aj,
                         minimo=0, minimo_estricto=True, maximo=168)
        hv = leer_numero(fila["horas_en_viaje"], "horas_en_viaje", aj, minimo=0)
        if hv > hc:
            raise Rechazo("horas_en_viaje mayor que horas_conectado",
                          "horas_en_viaje", fila["horas_en_viaje"])
        return {"semana": semana, "id_conductor": idc,
                "horas_conectado": round(hc, 1), "horas_en_viaje": round(hv, 1)}
    return validar


def validador_solicitud(zonas, conductores):
    def validar(fila, aj):
        idv = leer_id(fila["id_viaje"], "id_viaje", r"^V\d+$", aj)
        fecha = leer_fecha(fila["fecha_hora_solicitud"], "fecha_hora_solicitud", aj,
                           PERIODO_DESDE, PERIODO_HASTA)
        # El cierre de noviembre reutiliza los mismos id_viaje de 2025 con fechas
        # de 2026. Se califica con el año para no perder el mes nuevo ni editar
        # el Excel a mano (trazabilidad en fila_ajustada).
        id_calificado = f"{idv}-{fecha.year}"
        if id_calificado != idv:
            aj.append(("id_viaje", idv, id_calificado,
                       "id_viaje calificado con el año del viaje"))
            idv = id_calificado
        zo = leer_zona(fila["zona_origen"], "zona_origen", zonas, aj)
        zd = leer_zona(fila["zona_destino"], "zona_destino", zonas, aj)
        km = leer_numero(fila["km_estimados"], "km_estimados", aj, minimo=0)
        sug = leer_numero(fila["tarifa_sugerida"], "tarifa_sugerida", aj,
                          minimo=0, entero=True)
        prop = leer_numero(fila["tarifa_propuesta"], "tarifa_propuesta", aj, minimo=0)
        ofe = leer_numero(fila["ofertas_recibidas"], "ofertas_recibidas", aj,
                          minimo=0, entero=True)
        acord = _opcional(leer_numero, fila["tarifa_acordada"], "tarifa_acordada", aj, minimo=0)
        idc = None
        if not es_vacio(fila["id_conductor"]):
            idc = leer_id(fila["id_conductor"], "id_conductor", r"^CD\d{4}$", aj)
            if idc not in conductores:
                raise Rechazo("id_conductor inexistente", "id_conductor", fila["id_conductor"])
        esp = _opcional(leer_numero, fila["minutos_espera"], "minutos_espera", aj, minimo=0)
        estado = leer_catalogo(fila["estado"], "estado", ESTADOS, aj)
        cal = _opcional(leer_numero, fila["calificacion"], "calificacion", aj,
                        minimo=1, maximo=5, entero=True)
        return {
            "id_viaje": idv, "fecha_hora_solicitud": fecha,
            "cod_zona_origen": zo, "cod_zona_destino": zd,
            "km_estimados": round(km, 1), "tarifa_sugerida": int(sug),
            "tarifa_propuesta": prop, "ofertas_recibidas": int(ofe),
            "tarifa_acordada": acord, "id_conductor": idc,
            "minutos_espera": None if esp is None else round(esp, 1),
            "estado": estado, "calificacion": None if cal is None else int(cal),
        }
    return validar


def crear_validador(tipo, zonas=frozenset(), conductores=frozenset()):
    if tipo == "zonas":
        return validador_zona()
    if tipo == "conductores":
        return validador_conductor(zonas)
    if tipo == "conexiones":
        return validador_conexion(conductores)
    if tipo == "solicitudes":
        return validador_solicitud(zonas, conductores)
    raise ValueError(f"Tipo de archivo desconocido: {tipo}")


# --------------------------------------------------------------------------
# Motor: recorre las filas y reparte cada una entre «cargada» y «rechazada»
# --------------------------------------------------------------------------
@dataclass
class Resultado:
    tipo: str
    leidas: int = 0
    buenas: list = field(default_factory=list)      # [(numero_fila, dict)]
    rechazos: list = field(default_factory=list)    # [(numero_fila, columna, valor, motivo)]
    ajustes: list = field(default_factory=list)     # [(numero_fila, columna, original, final, regla)]

    @property
    def cargadas(self):
        return len(self.buenas)

    @property
    def rechazadas(self):
        return len(self.rechazos)

    @property
    def cuadra(self):
        return self.leidas == self.cargadas + self.rechazadas

    def motivos(self):
        return Counter(r[3] for r in self.rechazos)

    def reglas_aplicadas(self):
        return Counter((a[1], a[4]) for a in self.ajustes)


def procesar(filas, tipo, zonas=frozenset(), conductores=frozenset(),
             existentes=frozenset()):
    """filas: iterable de (numero_fila, dict). `existentes`: llaves que ya están en la base."""
    cfg = TIPOS[tipo]
    validar = crear_validador(tipo, zonas, conductores)
    res = Resultado(tipo)
    vistos = {}
    for numero, fila in filas:
        res.leidas += 1
        aj = []
        try:
            if all(es_vacio(v) for v in fila.values()):
                raise Rechazo("Fila vacía")
            reg = validar(fila, aj)
            llave = tuple(reg[c] for c in cfg["clave"])
            if llave in existentes:
                raise Rechazo("Ya está en la base (cargado antes)",
                              ",".join(cfg["clave"]), ",".join(map(str, llave)))
            if llave in vistos:
                if vistos[llave] == reg:
                    raise Rechazo("Fila duplicada", ",".join(cfg["clave"]),
                                  ",".join(map(str, llave)))
                raise Rechazo("Llave repetida con valores distintos",
                              ",".join(cfg["clave"]), ",".join(map(str, llave)))
        except Rechazo as r:
            res.rechazos.append((numero, r.columna, r.valor, r.motivo))
            continue
        vistos[llave] = reg
        res.buenas.append((numero, reg))
        res.ajustes.extend((numero, *a) for a in aj)
    return res
