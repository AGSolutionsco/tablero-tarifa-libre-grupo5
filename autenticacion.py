"""Autenticación y gestión de usuarios para el tablero Tarifa Libre.

La tabla utilizada es public.usuario, ya creada en esquema.sql:
    id_usuario, nombre, correo, clave_hash, perfil, activo

Este módulo no crea ni modifica el esquema. Recibe conexiones psycopg2 ya abiertas.
"""

from dataclasses import dataclass
import re

import bcrypt
from flask_login import LoginManager, UserMixin


PERFILES_VALIDOS = {"administrador", "consulta"}
LONGITUD_MINIMA_CLAVE = 10
LONGITUD_MAXIMA_BCRYPT = 72  # bcrypt solo procesa hasta 72 bytes.
ROUNDS_BCRYPT = 12


@dataclass
class Usuario(UserMixin):
    """Usuario compatible con Flask-Login. Nunca contiene la contraseña."""

    id_usuario: int
    nombre: str
    correo: str
    perfil: str
    activo: bool = True

    def get_id(self):
        return str(self.id_usuario)

    @property
    def is_active(self):
        return bool(self.activo)

    @property
    def es_administrador(self):
        return self.perfil == "administrador" and self.is_active


def normalizar_correo(correo):
    """Limpia y valida un correo electrónico básico."""
    if not isinstance(correo, str):
        raise ValueError("El correo debe ser texto.")

    valor = correo.strip().lower()
    patron = r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    if not re.fullmatch(patron, valor):
        raise ValueError("Ingrese un correo electrónico válido.")
    return valor


def validar_nombre(nombre):
    if not isinstance(nombre, str) or len(nombre.strip()) < 2:
        raise ValueError("El nombre debe contener al menos 2 caracteres.")
    return nombre.strip()


def validar_perfil(perfil):
    if not isinstance(perfil, str):
        raise ValueError("El perfil debe ser texto.")
    valor = perfil.strip().lower()
    if valor not in PERFILES_VALIDOS:
        raise ValueError("El perfil debe ser 'administrador' o 'consulta'.")
    return valor


def validar_clave(clave):
    """Valida longitud antes de pasar la clave a bcrypt."""
    if not isinstance(clave, str):
        raise ValueError("La contraseña debe ser texto.")
    if not clave:
        raise ValueError("La contraseña no puede estar vacía.")

    clave_bytes = clave.encode("utf-8")
    if len(clave_bytes) < LONGITUD_MINIMA_CLAVE:
        raise ValueError(
            f"La contraseña debe contener al menos {LONGITUD_MINIMA_CLAVE} caracteres."
        )
    if len(clave_bytes) > LONGITUD_MAXIMA_BCRYPT:
        raise ValueError(
            "La contraseña es demasiado larga para bcrypt (máximo 72 bytes UTF-8)."
        )
    return clave_bytes


def generar_hash_clave(clave):
    """Genera un hash bcrypt; nunca devuelve ni almacena texto plano."""
    clave_bytes = validar_clave(clave)
    return bcrypt.hashpw(
        clave_bytes,
        bcrypt.gensalt(rounds=ROUNDS_BCRYPT),
    ).decode("utf-8")


def verificar_clave(clave, clave_hash):
    """Compara una contraseña con un hash bcrypt almacenado."""
    try:
        clave_bytes = validar_clave(clave)
        if not isinstance(clave_hash, (str, bytes)):
            return False
        hash_bytes = clave_hash.encode("utf-8") if isinstance(clave_hash, str) else clave_hash
        return bcrypt.checkpw(clave_bytes, hash_bytes)
    except (ValueError, TypeError, UnicodeError):
        return False


def _usuario_desde_fila(fila):
    if not fila:
        return None
    return Usuario(
        id_usuario=int(fila[0]),
        nombre=fila[1],
        correo=fila[2],
        perfil=fila[3],
        activo=bool(fila[4]),
    )


def obtener_usuario_por_id(conn, id_usuario):
    """Carga un usuario activo para restaurar la sesión de Flask-Login."""
    try:
        identificador = int(id_usuario)
    except (TypeError, ValueError):
        return None

    with conn.cursor() as cur:
        cur.execute(
            """SELECT id_usuario, nombre, correo, perfil, activo
               FROM usuario
               WHERE id_usuario = %s AND activo = TRUE""",
            (identificador,),
        )
        return _usuario_desde_fila(cur.fetchone())


def autenticar_usuario(conn, correo, clave):
    """Devuelve Usuario si correo/clave son válidos y la cuenta está activa."""
    correo_normalizado = normalizar_correo(correo)
    if not isinstance(clave, str) or not clave:
        return None

    with conn.cursor() as cur:
        cur.execute(
            """SELECT id_usuario, nombre, correo, perfil, activo, clave_hash
               FROM usuario
               WHERE LOWER(correo) = %s""",
            (correo_normalizado,),
        )
        fila = cur.fetchone()

    if not fila:
        return None

    id_usuario, nombre, correo_db, perfil, activo, clave_hash = fila
    if not activo or not verificar_clave(clave, clave_hash):
        return None

    return Usuario(
        id_usuario=int(id_usuario),
        nombre=nombre,
        correo=correo_db,
        perfil=perfil,
        activo=bool(activo),
    )


def crear_usuario(conn, nombre, correo, clave, perfil):
    """Crea un usuario y confirma la transacción. El correo es único en BD."""
    nombre = validar_nombre(nombre)
    correo = normalizar_correo(correo)
    perfil = validar_perfil(perfil)
    clave_hash = generar_hash_clave(clave)

    try:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO usuario (nombre, correo, clave_hash, perfil, activo)
                   VALUES (%s, %s, %s, %s, TRUE)
                   RETURNING id_usuario""",
                (nombre, correo, clave_hash, perfil),
            )
            fila = cur.fetchone()
            if not fila:
                raise RuntimeError("PostgreSQL no devolvió el identificador del usuario.")
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return Usuario(
        id_usuario=int(fila[0]),
        nombre=nombre,
        correo=correo,
        perfil=perfil,
        activo=True,
    )


def listar_usuarios(conn):
    """Lista usuarios sin exponer sus hashes de contraseña."""
    with conn.cursor() as cur:
        cur.execute(
            """SELECT id_usuario, nombre, correo, perfil, activo
               FROM usuario
               ORDER BY id_usuario"""
        )
        return [_usuario_desde_fila(fila) for fila in cur.fetchall()]


def cambiar_estado_usuario(conn, id_usuario, activo, actor_id=None):
    """Activa/desactiva una cuenta y protege al último administrador activo."""
    if not isinstance(activo, bool):
        raise ValueError("El estado debe ser verdadero o falso.")

    try:
        id_usuario = int(id_usuario)
        actor_id = int(actor_id) if actor_id is not None else None
    except (TypeError, ValueError):
        raise ValueError("Identificador de usuario inválido.")

    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT perfil, activo
                   FROM usuario
                   WHERE id_usuario = %s
                   FOR UPDATE""",
                (id_usuario,),
            )
            fila = cur.fetchone()
            if not fila:
                raise ValueError("El usuario indicado no existe.")

            perfil_actual, estado_actual = fila
            if not activo and actor_id == id_usuario:
                raise ValueError("No puedes desactivar tu propia cuenta.")

            if not activo and perfil_actual == "administrador" and estado_actual:
                cur.execute(
                    """SELECT COUNT(*)
                       FROM usuario
                       WHERE perfil = 'administrador' AND activo = TRUE"""
                )
                administradores_activos = cur.fetchone()[0]
                if administradores_activos <= 1:
                    raise ValueError("No puedes desactivar el último administrador activo.")

            cur.execute(
                "UPDATE usuario SET activo = %s WHERE id_usuario = %s",
                (activo, id_usuario),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return True


def configurar_login(servidor_flask, fabrica_conexion):
    """Configura Flask-Login y su cargador usando conexiones psycopg2."""
    login_manager = LoginManager()
    login_manager.session_protection = "strong"
    login_manager.login_view = "login"
    login_manager.init_app(servidor_flask)

    @login_manager.user_loader
    def cargar_usuario(id_usuario):
        conn = fabrica_conexion()
        try:
            return obtener_usuario_por_id(conn, id_usuario)
        finally:
            conn.close()

    return login_manager


def es_administrador(usuario):
    """Verificación central del rol administrador."""
    return bool(usuario and usuario.is_authenticated and usuario.es_administrador)
