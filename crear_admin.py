"""Crea el primer administrador de Tarifa Libre mediante consola segura.

Uso desde la raíz del proyecto:
    py crear_admin.py

Las contraseñas se solicitan con getpass y no se muestran en pantalla.
"""
from getpass import getpass

import carga
from autenticacion import crear_usuario


def main():
    conn = carga.conectar()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT COUNT(*) FROM usuario
                   WHERE perfil = 'administrador' AND activo = TRUE"""
            )
            administradores = cur.fetchone()[0]

        if administradores:
            print("Ya existe al menos un administrador activo. No se creó otro.")
            return

        nombre = input("Nombre del administrador: ").strip()
        correo = input("Correo del administrador: ").strip()
        clave = getpass("Contraseña (mínimo 10 caracteres): ")
        confirmacion = getpass("Repita la contraseña: ")

        if clave != confirmacion:
            print("Las contraseñas no coinciden. No se creó el usuario.")
            return

        usuario = crear_usuario(
            conn,
            nombre=nombre,
            correo=correo,
            clave=clave,
            perfil="administrador",
        )
        print(f"Administrador creado correctamente: {usuario.correo}")
        print("Guarde las credenciales en un lugar seguro.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
