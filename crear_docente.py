"""Crea o actualiza el usuario docente (perfil administrador).

Uso:
    py crear_docente.py

Lee DB_* y FLASK_SECRET_KEY desde .env.
Pide la contraseña por consola (getpass) para no dejarla en el historial.
El correo por defecto es docente@uac.edu.co y el nombre «docente».
"""
from getpass import getpass

import carga
from autenticacion import crear_usuario, generar_hash_clave, normalizar_correo


CORREO_DOCENTE = "docente@uac.edu.co"
NOMBRE_DOCENTE = "docente"


def main():
    conn = carga.conectar()
    try:
        correo = normalizar_correo(CORREO_DOCENTE)
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id_usuario, perfil FROM usuario WHERE LOWER(correo) = %s",
                (correo,),
            )
            fila = cur.fetchone()

        clave = getpass("Contraseña para el usuario docente (mínimo 10 caracteres): ")
        confirmacion = getpass("Repita la contraseña: ")
        if clave != confirmacion:
            print("Las contraseñas no coinciden.")
            return

        if fila:
            id_usuario = fila[0]
            clave_hash = generar_hash_clave(clave)
            with conn.cursor() as cur:
                cur.execute(
                    """UPDATE usuario
                       SET nombre = %s, clave_hash = %s, perfil = 'administrador', activo = TRUE
                       WHERE id_usuario = %s""",
                    (NOMBRE_DOCENTE, clave_hash, id_usuario),
                )
            conn.commit()
            print(f"Usuario docente actualizado: {correo} (id={id_usuario}, administrador).")
        else:
            usuario = crear_usuario(
                conn,
                nombre=NOMBRE_DOCENTE,
                correo=correo,
                clave=clave,
                perfil="administrador",
            )
            print(f"Usuario docente creado: {usuario.correo} (id={usuario.id_usuario}).")

        print("Envíe la contraseña al docente solo por el campo «Texto en línea» de EXIA.")
        print("No la escriba en el documento ni en el repositorio.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
