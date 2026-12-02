from autenticacion import (
    Usuario,
    normalizar_correo,
    validar_nombre,
    validar_perfil,
    validar_clave,
    generar_hash_clave,
    verificar_clave,
    autenticar_usuario,
    crear_usuario,
    obtener_usuario_por_id,
    es_administrador,
)


class CursorFalso:
    def __init__(self, fila=None, filas=None, error=None):
        self.fila = fila
        self.filas = filas or []
        self.error = error
        self.sql = None
        self.parametros = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, sql, parametros=None):
        self.sql = sql
        self.parametros = parametros
        if self.error:
            raise self.error

    def fetchone(self):
        return self.fila

    def fetchall(self):
        return self.filas


class ConexionFalsa:
    def __init__(self, cursor):
        self.cursor_falso = cursor
        self.commit_llamado = False
        self.rollback_llamado = False
        self.closed = False

    def cursor(self):
        return self.cursor_falso

    def commit(self):
        self.commit_llamado = True

    def rollback(self):
        self.rollback_llamado = True

    def close(self):
        self.closed = True


def test_normalizar_correo():
    assert normalizar_correo("  Jose@Correo.COM ") == "jose@correo.com"


def test_correo_invalido():
    import pytest
    with pytest.raises(ValueError):
        normalizar_correo("correo-invalido")


def test_validar_nombre():
    assert validar_nombre("  José Vargas  ") == "José Vargas"


def test_nombre_invalido():
    import pytest
    with pytest.raises(ValueError):
        validar_nombre(" ")


def test_validar_perfil_administrador():
    assert validar_perfil("ADMINISTRADOR") == "administrador"


def test_validar_perfil_consulta():
    assert validar_perfil("consulta") == "consulta"


def test_perfil_invalido():
    import pytest
    with pytest.raises(ValueError):
        validar_perfil("superusuario")


def test_clave_corta_rechazada():
    import pytest
    with pytest.raises(ValueError):
        validar_clave("12345")


def test_clave_superior_a_limite_bcrypt_rechazada():
    import pytest
    with pytest.raises(ValueError):
        validar_clave("á" * 40)  # 80 bytes UTF-8.


def test_hash_bcrypt_verifica_clave_correcta():
    clave = "ClaveSegura2026!"
    hash_clave = generar_hash_clave(clave)
    assert hash_clave.startswith(("$2b$", "$2a$", "$2y$"))
    assert verificar_clave(clave, hash_clave)


def test_hashes_diferentes_para_misma_clave():
    clave = "ClaveSegura2026!"
    assert generar_hash_clave(clave) != generar_hash_clave(clave)


def test_clave_incorrecta_no_autentica():
    hash_clave = generar_hash_clave("ClaveSegura2026!")
    assert not verificar_clave("OtraClave2026!", hash_clave)


def test_hash_malformado_no_autentica():
    assert not verificar_clave("ClaveSegura2026!", "no-es-un-hash")


def test_crear_usuario_guarda_hash_y_confirma():
    cursor = CursorFalso(fila=(17,))
    conn = ConexionFalsa(cursor)

    usuario = crear_usuario(
        conn,
        "José Vargas",
        " JOSE@CORREO.COM ",
        "ClaveSegura2026!",
        "administrador",
    )

    assert usuario.id_usuario == 17
    assert usuario.correo == "jose@correo.com"
    assert usuario.perfil == "administrador"
    assert cursor.sql.startswith("INSERT INTO usuario")
    assert cursor.parametros[2].startswith("$2")
    assert cursor.parametros[2] != "ClaveSegura2026!"
    assert conn.commit_llamado
    assert not conn.rollback_llamado


def test_crear_usuario_hace_rollback_si_falla():
    cursor = CursorFalso(error=RuntimeError("Error simulado de base de datos"))
    conn = ConexionFalsa(cursor)

    import pytest
    with pytest.raises(RuntimeError):
        crear_usuario(
            conn,
            "Usuario Prueba",
            "prueba@correo.com",
            "ClaveSegura2026!",
            "consulta",
        )

    assert conn.rollback_llamado
    assert not conn.commit_llamado


def test_autenticar_usuario_correcto():
    clave = "ClaveSegura2026!"
    hash_clave = generar_hash_clave(clave)
    cursor = CursorFalso(
        fila=(17, "José Vargas", "jose@correo.com", "administrador", True, hash_clave)
    )
    usuario = autenticar_usuario(ConexionFalsa(cursor), "JOSE@CORREO.COM", clave)

    assert usuario is not None
    assert usuario.id_usuario == 17
    assert usuario.es_administrador


def test_autenticar_usuario_con_clave_incorrecta():
    hash_clave = generar_hash_clave("ClaveSegura2026!")
    cursor = CursorFalso(
        fila=(17, "José Vargas", "jose@correo.com", "administrador", True, hash_clave)
    )
    usuario = autenticar_usuario(
        ConexionFalsa(cursor), "jose@correo.com", "ClaveIncorrecta2026!"
    )
    assert usuario is None


def test_autenticar_usuario_inactivo():
    hash_clave = generar_hash_clave("ClaveSegura2026!")
    cursor = CursorFalso(
        fila=(17, "José Vargas", "jose@correo.com", "administrador", False, hash_clave)
    )
    usuario = autenticar_usuario(ConexionFalsa(cursor), "jose@correo.com", "ClaveSegura2026!")
    assert usuario is None


def test_obtener_usuario_por_id():
    cursor = CursorFalso(fila=(17, "José Vargas", "jose@correo.com", "consulta", True))
    usuario = obtener_usuario_por_id(ConexionFalsa(cursor), "17")
    assert usuario.id_usuario == 17
    assert usuario.perfil == "consulta"


def test_id_invalido_no_carga_usuario():
    cursor = CursorFalso(fila=None)
    usuario = obtener_usuario_por_id(ConexionFalsa(cursor), "no-es-numero")
    assert usuario is None


def test_es_administrador():
    admin = Usuario(1, "Admin", "admin@correo.com", "administrador", True)
    consulta = Usuario(2, "Consulta", "consulta@correo.com", "consulta", True)
    inactivo = Usuario(3, "Inactivo", "inactivo@correo.com", "administrador", False)

    assert es_administrador(admin)
    assert not es_administrador(consulta)
    assert not es_administrador(inactivo)
    assert not es_administrador(None)
