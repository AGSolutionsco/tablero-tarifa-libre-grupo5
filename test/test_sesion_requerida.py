"""Comprueba que, sin sesión, la app redirige al inicio de sesión."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault(
    "FLASK_SECRET_KEY",
    "clave-de-prueba-momento4-no-usar-en-produccion-32b",
)
# Evita que app_carga intente conectar a PostgreSQL al importar zonas en layout.
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_NAME", "prueba")
os.environ.setdefault("DB_USER", "prueba")
os.environ.setdefault("DB_PASSWORD", "prueba")


@pytest.fixture(scope="module")
def cliente():
    import app_carga

    app_carga.server.config["TESTING"] = True
    with app_carga.server.test_client() as client:
        yield client


def test_raiz_sin_sesion_redirige_a_login(cliente):
    respuesta = cliente.get("/", follow_redirects=False)
    assert respuesta.status_code in (301, 302, 303, 307, 308)
    ubicacion = respuesta.headers.get("Location", "")
    assert "/login" in ubicacion


def test_login_es_accesible_sin_sesion(cliente):
    respuesta = cliente.get("/login")
    assert respuesta.status_code == 200
    cuerpo = respuesta.get_data(as_text=True).lower()
    assert "iniciar sesión" in cuerpo or "contraseña" in cuerpo
