"""Aplicación integrada de Tarifa Libre para el Momento 3.

Incluye el tablero de indicadores y conserva la pantalla de carga del Momento 2.

Ejecución local:
    py app_carga_momento3_auth.py
    http://127.0.0.1:8050

Requiere FLASK_SECRET_KEY en el archivo .env. Incluye inicio de sesión,
perfiles, carga exclusiva para administradores y gestión de usuarios.
"""

import base64
import hmac
import os
import secrets
from datetime import date, timedelta
from decimal import Decimal
from urllib.parse import urljoin, urlparse

from flask import redirect, render_template_string, request, session, url_for
from flask_login import current_user, login_user, logout_user

import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, callback_context, dcc, html

import carga
from detalle import obtener_detalle_por_zona, obtener_detalle_por_zona_hora
from filtros import construir_condiciones_sql, normalizar_filtros
from indicadores import INDICADORES, calcular_todos
from lectura import ErrorArchivo, detectar_tipo
from autenticacion import (
    autenticar_usuario,
    cambiar_estado_usuario,
    configurar_login,
    crear_usuario,
    es_administrador,
    listar_usuarios,
)


# ---------------------------------------------------------------------
# Configuración visual
# ---------------------------------------------------------------------

ROJO = "#8b0000"
FONDO = "#f4f5f7"
BLANCO = "#ffffff"
TEXTO = "#202938"
SECUNDARIO = "#687386"
COLORES_SEMAFORO = {
    "verde": "#16834a",
    "amarillo": "#d69e22",
    "rojo": "#c0392b",
}

FECHA_INICIO_PREDETERMINADA = "2026-10-01"
FECHA_FIN_PREDETERMINADA = "2026-10-31"

TIPOS_OPC = [
    {"label": "1. Zonas (zonas.csv)", "value": "zonas"},
    {"label": "2. Conductores", "value": "conductores"},
    {"label": "3. Conexiones de conductores", "value": "conexiones"},
    {"label": "4. Solicitudes de viaje", "value": "solicitudes"},
]

app = Dash(__name__, title="Tarifa Libre · Tablero de operaciones")
server = app.server

# Carga las variables ya utilizadas por carga.py y exige una clave de sesión.
carga.cargar_env()
SECRET_KEY = os.environ.get("FLASK_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError(
        "Falta FLASK_SECRET_KEY en .env. Genérela con "
        "py -c \"import secrets; print(secrets.token_hex(32))\" "
        "y agréguela al archivo .env. No la publique en GitHub."
    )

server.config.update(
    SECRET_KEY=SECRET_KEY,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
)

login_manager = configurar_login(server, carga.conectar)

LOGIN_HTML = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Iniciar sesión · Tarifa Libre</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; display: grid; place-items: center;
           padding: 20px; background: #f4f5f7; font-family: Arial, sans-serif; color: #202938; }
    .card { width: min(100%, 420px); background: white; border: 1px solid #e4e7ec;
            border-radius: 14px; padding: 30px; box-shadow: 0 8px 28px rgba(0,0,0,.08); }
    .brand { display: flex; align-items: center; gap: 12px; margin-bottom: 24px; }
    .logo { background: #8b0000; color: white; font-weight: 800; border-radius: 8px;
            padding: 12px; }
    h1 { font-size: 23px; margin: 0; }
    p { color: #687386; margin-top: 5px; }
    label { display: block; font-weight: 600; margin: 16px 0 6px; }
    input { width: 100%; padding: 12px; border: 1px solid #cbd2dc; border-radius: 7px; font-size: 15px; }
    button { width: 100%; margin-top: 22px; padding: 12px; border: 0; border-radius: 7px;
             color: white; background: #8b0000; font-weight: 700; font-size: 15px; cursor: pointer; }
    .error { background: #fff0f0; color: #a32121; padding: 10px; border-radius: 7px; margin: 14px 0; }
    .foot { margin-top: 18px; font-size: 12px; color: #687386; text-align: center; }
  </style>
</head>
<body>
  <main class="card">
    <div class="brand"><div class="logo">TL</div><div><h1>Tarifa Libre</h1><p>Tablero de operaciones · Grupo 5</p></div></div>
    <h2>Iniciar sesión</h2>
    {% if error %}<div class="error">{{ error }}</div>{% endif %}
    <form method="post" action="/login">
      <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
      <input type="hidden" name="next" value="{{ next_url }}">
      <label for="correo">Correo</label>
      <input id="correo" name="correo" type="email" autocomplete="username" required autofocus>
      <label for="clave">Contraseña</label>
      <input id="clave" name="clave" type="password" autocomplete="current-password" required>
      <button type="submit">Ingresar</button>
    </form>
    <div class="foot">Acceso exclusivo para usuarios autorizados.</div>
  </main>
</body>
</html>"""


def _destino_seguro(destino):
    if not destino:
        return "/"
    referencia = urlparse(urljoin(request.host_url, destino))
    origen = urlparse(request.host_url)
    if referencia.scheme in ("http", "https") and referencia.netloc == origen.netloc:
        return destino
    return "/"


@server.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect("/")

    if request.method == "GET":
        # Mantener un token por sesión. No regenerarlo en cada GET porque
        # navegadores y extensiones pueden solicitar favicon/recursos en paralelo.
        token = session.get("login_csrf")
        if not token:
            token = secrets.token_urlsafe(32)
            session["login_csrf"] = token
        return render_template_string(
            LOGIN_HTML,
            csrf_token=token,
            next_url=_destino_seguro(request.args.get("next")),
            error=None,
        )

    token_formulario = request.form.get("csrf_token", "")
    token_sesion = session.get("login_csrf", "")
    if not token_formulario or not token_sesion or not hmac.compare_digest(token_formulario, token_sesion):
        # Si falta o no coincide el token, emitir uno nuevo para el siguiente intento.
        nuevo_token = secrets.token_urlsafe(32)
        session["login_csrf"] = nuevo_token
        return render_template_string(
            LOGIN_HTML,
            csrf_token=nuevo_token,
            next_url="/",
            error="La solicitud expiró. Recargue la página e inténtelo nuevamente.",
        ), 400

    # Consumir el token una vez validado, antes de comprobar las credenciales.
    session.pop("login_csrf", None)
    correo = request.form.get("correo", "")
    clave = request.form.get("clave", "")
    try:
        conn = carga.conectar()
        try:
            usuario = autenticar_usuario(conn, correo, clave)
        finally:
            conn.close()
    except Exception:
        usuario = None

    if usuario is None:
        token = secrets.token_urlsafe(32)
        session["login_csrf"] = token
        return render_template_string(
            LOGIN_HTML,
            csrf_token=token,
            next_url=_destino_seguro(request.form.get("next")),
            error="Correo o contraseña incorrectos, o cuenta inactiva.",
        ), 401

    login_user(usuario, remember=False, fresh=True)
    session.permanent = True
    return redirect(_destino_seguro(request.form.get("next")))


@server.before_request
def exigir_sesion():
    # Permitir la pantalla de acceso y recursos estáticos del navegador.
    # El navegador puede solicitar favicon/robots automáticamente; no deben
    # provocar redirecciones adicionales al formulario de login.
    if request.endpoint in ("login", "static") or request.path in ("/favicon.ico", "/robots.txt"):
        return None
    if not current_user.is_authenticated:
        return redirect(url_for("login", next=request.url))
    return None



# ---------------------------------------------------------------------
# Funciones auxiliares de base de datos
# ---------------------------------------------------------------------

def consultar_zonas():
    """Obtiene el catálogo de zonas para el selector."""
    conn = carga.conectar()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT cod_zona, nombre FROM zona ORDER BY nombre, cod_zona"
            )
            return cur.fetchall()
    finally:
        conn.close()


def consultar_solicitudes_por_zona(conn, fecha_inicio, fecha_fin, zona):
    """Agrega solicitudes y solicitudes sin conductor por zona de origen."""
    condiciones, parametros = construir_condiciones_sql(
        fecha_columna="s.fecha_hora_solicitud",
        zona_columna="s.cod_zona_origen",
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        zona=zona,
    )

    sql = f"""
        SELECT
            z.cod_zona,
            z.nombre AS zona,
            COUNT(*) AS solicitudes_totales,
            COUNT(*) FILTER (
                WHERE s.estado = 'Sin conductor'
            ) AS solicitudes_sin_conductor,
            100.0 * COUNT(*) FILTER (
                WHERE s.estado = 'Sin conductor'
            ) / NULLIF(COUNT(*), 0) AS porcentaje_sin_conductor
        FROM solicitud AS s
        INNER JOIN zona AS z
            ON s.cod_zona_origen = z.cod_zona
        WHERE {condiciones}
        GROUP BY z.cod_zona, z.nombre
        ORDER BY porcentaje_sin_conductor DESC, solicitudes_totales DESC
    """

    with conn.cursor() as cur:
        cur.execute(sql, parametros)
        return cur.fetchall()


def consultar_solicitudes_por_zona_hora(conn, fecha_inicio, fecha_fin, zona):
    """Agrega solicitudes por zona de origen y hora del día."""
    condiciones, parametros = construir_condiciones_sql(
        fecha_columna="s.fecha_hora_solicitud",
        zona_columna="s.cod_zona_origen",
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        zona=zona,
    )

    sql = f"""
        SELECT
            z.cod_zona,
            z.nombre AS zona,
            EXTRACT(HOUR FROM s.fecha_hora_solicitud)::INTEGER AS hora,
            COUNT(*) AS solicitudes_totales,
            COUNT(*) FILTER (
                WHERE s.estado = 'Sin conductor'
            ) AS solicitudes_sin_conductor,
            100.0 * COUNT(*) FILTER (
                WHERE s.estado = 'Sin conductor'
            ) / NULLIF(COUNT(*), 0) AS porcentaje_sin_conductor
        FROM solicitud AS s
        INNER JOIN zona AS z
            ON s.cod_zona_origen = z.cod_zona
        WHERE {condiciones}
        GROUP BY z.cod_zona, z.nombre,
                 EXTRACT(HOUR FROM s.fecha_hora_solicitud)
        ORDER BY z.nombre, hora
    """

    with conn.cursor() as cur:
        cur.execute(sql, parametros)
        return cur.fetchall()


def consultar_evolucion_diaria(conn, fecha_inicio, fecha_fin, zona):
    """Calcula el porcentaje diario de solicitudes sin conductor."""
    condiciones, parametros = construir_condiciones_sql(
        fecha_columna="s.fecha_hora_solicitud",
        zona_columna="s.cod_zona_origen",
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        zona=zona,
    )

    sql = f"""
        SELECT
            DATE(s.fecha_hora_solicitud) AS dia,
            COUNT(*) AS solicitudes_totales,
            COUNT(*) FILTER (
                WHERE s.estado = 'Sin conductor'
            ) AS solicitudes_sin_conductor,
            100.0 * COUNT(*) FILTER (
                WHERE s.estado = 'Sin conductor'
            ) / NULLIF(COUNT(*), 0) AS porcentaje_sin_conductor
        FROM solicitud AS s
        WHERE {condiciones}
        GROUP BY DATE(s.fecha_hora_solicitud)
        ORDER BY dia
    """

    with conn.cursor() as cur:
        cur.execute(sql, parametros)
        return cur.fetchall()


# ---------------------------------------------------------------------
# Componentes visuales reutilizables
# ---------------------------------------------------------------------

def tabla(encabezados, filas, max_filas=None):
    """Construye una tabla HTML sencilla y adaptable al ancho disponible."""
    filas = filas[:max_filas] if max_filas else filas
    return html.Div(
        html.Table(
            [
                html.Thead(
                    html.Tr([
                        html.Th(
                            encabezado,
                            style={
                                "background": ROJO,
                                "color": "white",
                                "padding": "8px",
                                "textAlign": "left",
                                "whiteSpace": "nowrap",
                            },
                        )
                        for encabezado in encabezados
                    ])
                ),
                html.Tbody([
                    html.Tr([
                        html.Td(
                            formatear_celda(valor),
                            style={
                                "padding": "7px 8px",
                                "borderBottom": "1px solid #e5e7eb",
                                "whiteSpace": "nowrap",
                            },
                        )
                        for valor in fila
                    ])
                    for fila in filas
                ]),
            ],
            style={"borderCollapse": "collapse", "width": "100%", "fontSize": "13px"},
        ),
        style={"overflowX": "auto", "width": "100%"},
    )


def formatear_celda(valor):
    if valor is None:
        return "—"
    if hasattr(valor, "strftime"):
        return valor.strftime("%d/%m/%Y %H:%M") if hasattr(valor, "hour") else valor.strftime("%d/%m/%Y")
    if isinstance(valor, Decimal):
        return f"{float(valor):,.2f}"
    return str(valor)


def tarjeta_indicador(resultado):
    color = COLORES_SEMAFORO.get(resultado.get("semaforo"), "#9ca3af")
    valor = resultado.get("valor")
    unidad = resultado.get("unidad", "")

    if valor is None:
        texto_valor = "Sin datos"
    elif unidad == "minutos":
        texto_valor = f"{valor:.2f} min"
    else:
        texto_valor = f"{valor:.2f} %"

    etiqueta_color = resultado.get("semaforo") or "sin datos"

    return html.Div(
        [
            html.Div(
                resultado["nombre"],
                style={"fontSize": "14px", "fontWeight": "600", "color": SECUNDARIO},
            ),
            html.Div(
                texto_valor,
                style={"fontSize": "30px", "fontWeight": "700", "color": color, "margin": "8px 0"},
            ),
            html.Div(
                f"Meta: {resultado['meta']}",
                style={"fontSize": "12px", "color": SECUNDARIO},
            ),
            html.Span(
                etiqueta_color.upper(),
                style={
                    "display": "inline-block",
                    "marginTop": "10px",
                    "padding": "4px 9px",
                    "borderRadius": "14px",
                    "background": color,
                    "color": "white",
                    "fontSize": "10px",
                    "fontWeight": "700",
                },
            ),
        ],
        style={
            "background": BLANCO,
            "border": "1px solid #e4e7ec",
            "borderLeft": f"5px solid {color}",
            "borderRadius": "9px",
            "padding": "15px",
            "boxShadow": "0 1px 3px rgba(0,0,0,.05)",
            "minWidth": "0",
        },
    )


def tarjeta_carga(valor, etiqueta, color):
    return html.Div(
        [
            html.Div(
                f"{valor:,}".replace(",", "."),
                style={"fontSize": "30px", "fontWeight": "bold", "color": color},
            ),
            html.Div(etiqueta, style={"color": SECUNDARIO, "fontSize": "13px"}),
        ],
        style={"flex": "1", "textAlign": "center", "minWidth": "90px"},
    )


def panel(titulo, contenido, subtitulo=None):
    hijos = [
        html.H3(titulo, style={"margin": "0 0 8px", "fontSize": "17px", "color": TEXTO}),
    ]
    if subtitulo:
        hijos.append(html.P(subtitulo, style={"margin": "0 0 12px", "fontSize": "12px", "color": SECUNDARIO}))
    hijos.append(contenido)
    return html.Div(
        hijos,
        style={
            "background": BLANCO,
            "border": "1px solid #e4e7ec",
            "borderRadius": "10px",
            "padding": "15px",
            "minWidth": "0",
        },
    )


def figura_vacia(mensaje):
    figura = go.Figure()
    figura.update_layout(
        annotations=[{"text": mensaje, "xref": "paper", "yref": "paper", "x": 0.5, "y": 0.5, "showarrow": False, "font": {"color": SECUNDARIO}}],
        xaxis={"visible": False},
        yaxis={"visible": False},
        height=420,
        margin={"l": 35, "r": 25, "t": 25, "b": 35},
        paper_bgcolor=BLANCO,
        plot_bgcolor=BLANCO,
    )
    return figura


# ---------------------------------------------------------------------
# Construcción de gráficas
# ---------------------------------------------------------------------

def construir_grafica_zonas(filas):
    if not filas:
        return figura_vacia("No hay solicitudes para los filtros seleccionados.")

    import pandas as pd

    df = pd.DataFrame(
        filas,
        columns=[
            "cod_zona", "zona", "solicitudes_totales",
            "solicitudes_sin_conductor", "porcentaje_sin_conductor",
        ],
    )
    df["porcentaje_sin_conductor"] = df["porcentaje_sin_conductor"].astype(float)
    df = df.sort_values("porcentaje_sin_conductor", ascending=True)

    fig = px.bar(
        df,
        x="porcentaje_sin_conductor",
        y="cod_zona",
        orientation="h",
        color="porcentaje_sin_conductor",
        color_continuous_scale=["#2ca25f", "#f0c44d", "#c0392b"],
        custom_data=["cod_zona", "zona", "solicitudes_totales", "solicitudes_sin_conductor"],
        labels={
            "porcentaje_sin_conductor": "% sin conductor",
            "cod_zona": "Zona",
        },
    )
    fig.update_traces(
        hovertemplate=(
            "Zona: %{customdata[1]} (%{customdata[0]})<br>"
            "Solicitudes: %{customdata[2]}<br>"
            "Sin conductor: %{customdata[3]}<br>"
            "Porcentaje: %{x:.2f}%<extra></extra>"
        )
    )
    fig.update_layout(
        height=430,
        margin={"l": 75, "r": 25, "t": 20, "b": 55},
        coloraxis_showscale=False,
        xaxis_title="Solicitudes sin conductor (%)",
        yaxis_title="Código de zona",
        yaxis={"automargin": True, "tickfont": {"size": 12}},
        xaxis={"automargin": True, "title": {"standoff": 12}},
        paper_bgcolor=BLANCO,
        plot_bgcolor=BLANCO,
        clickmode="event+select",
    )
    return fig


def construir_mapa_calor(filas):
    if not filas:
        return figura_vacia("No hay combinaciones para los filtros seleccionados.")

    zonas = {}
    for cod_zona, nombre, hora, total, sin_conductor, porcentaje in filas:
        zonas[cod_zona] = nombre

    codigos = sorted(zonas, key=lambda codigo: zonas[codigo])
    horas = list(range(24))
    valores = {codigo: {hora: None for hora in horas} for codigo in codigos}
    custom = {
        codigo: {hora: [zonas[codigo], 0, 0] for hora in horas}
        for codigo in codigos
    }

    for cod_zona, nombre, hora, total, sin_conductor, porcentaje in filas:
        valores[cod_zona][int(hora)] = float(porcentaje)
        custom[cod_zona][int(hora)] = [nombre, int(total), int(sin_conductor)]

    z = [[valores[codigo][hora] for hora in horas] for codigo in codigos]
    customdata = [[custom[codigo][hora] for hora in horas] for codigo in codigos]

    fig = go.Figure(
        data=go.Heatmap(
            x=horas,
            y=codigos,
            z=z,
            customdata=customdata,
            colorscale=[[0, "#2ca25f"], [0.5, "#f0c44d"], [1, "#c0392b"]],
            zmin=0,
            zmax=100,
            colorbar={"title": "% sin<br>conductor"},
            hovertemplate=(
                "Zona: %{customdata[0]} (%{y})<br>Hora: %{x}:00<br>"
                "Solicitudes: %{customdata[1]}<br>"
                "Sin conductor: %{customdata[2]}<br>"
                "Porcentaje: %{z:.2f}%<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        height=430,
        margin={"l": 65, "r": 65, "t": 20, "b": 60},
        xaxis={"title": {"text": "Hora del día", "standoff": 14}, "dtick": 1, "tickfont": {"size": 10}},
        yaxis={
            "title": "Código de zona",
            "tickmode": "array",
            "tickvals": codigos,
            "ticktext": codigos,
            "automargin": True,
            "tickfont": {"size": 11},
        },
        paper_bgcolor=BLANCO,
        plot_bgcolor=BLANCO,
    )
    return fig


def construir_grafica_temporal(filas):
    if not filas:
        return figura_vacia("No hay datos diarios para los filtros seleccionados.")

    import pandas as pd

    df = pd.DataFrame(
        filas,
        columns=["dia", "solicitudes_totales", "solicitudes_sin_conductor", "porcentaje_sin_conductor"],
    )
    df["porcentaje_sin_conductor"] = df["porcentaje_sin_conductor"].astype(float)
    df["dia"] = pd.to_datetime(df["dia"])

    fig = px.line(
        df,
        x="dia",
        y="porcentaje_sin_conductor",
        markers=True,
        custom_data=["solicitudes_totales", "solicitudes_sin_conductor"],
        labels={"dia": "Día", "porcentaje_sin_conductor": "% sin conductor"},
    )
    fig.update_traces(
        line={"color": ROJO, "width": 3},
        hovertemplate=(
            "%{x|%d/%m/%Y}<br>"
            "Solicitudes: %{customdata[0]}<br>"
            "Sin conductor: %{customdata[1]}<br>"
            "Porcentaje: %{y:.2f}%<extra></extra>"
        ),
    )
    fig.update_layout(
        height=310,
        margin={"l": 45, "r": 15, "t": 10, "b": 40},
        xaxis_title="Fecha",
        yaxis_title="Solicitudes sin conductor (%)",
        paper_bgcolor=BLANCO,
        plot_bgcolor=BLANCO,
    )
    return fig


# ---------------------------------------------------------------------
# Pantalla de carga del Momento 2 (conservada)
# ---------------------------------------------------------------------

def archivos_aplicados():
    conn = carga.conectar()
    try:
        filas = [
            (
                nombre,
                fecha.strftime("%d/%m/%Y %H:%M"),
                f"{leidas:,}".replace(",", "."),
                f"{cargadas:,}".replace(",", "."),
                f"{rechazadas:,}".replace(",", "."),
            )
            for _, nombre, fecha, leidas, cargadas, rechazadas in carga.listar_archivos(conn)
        ]
    finally:
        conn.close()
    return tabla(["Archivo", "Cargado", "Leídas", "Cargadas", "Rechazadas"], filas)



def crear_pantalla_usuarios():
    """Panel administrativo para crear, listar y activar/desactivar usuarios."""
    return html.Div(
        [
            html.H2("Gestión de usuarios", style={"color": TEXTO}),
            html.P("Solo el perfil administrador puede gestionar las cuentas.", style={"color": SECUNDARIO}),
            html.Div(
                [
                    html.Div([
                        html.Label("Nombre"),
                        dcc.Input(id="nuevo-nombre", type="text", placeholder="Nombre del usuario", style={"width": "100%", "padding": "10px"}),
                    ], style={"flex": "1", "minWidth": "220px"}),
                    html.Div([
                        html.Label("Correo"),
                        dcc.Input(id="nuevo-correo", type="email", placeholder="correo@ejemplo.com", style={"width": "100%", "padding": "10px"}),
                    ], style={"flex": "1", "minWidth": "220px"}),
                    html.Div([
                        html.Label("Contraseña (mínimo 10 caracteres)"),
                        dcc.Input(id="nuevo-clave", type="password", placeholder="Contraseña segura", style={"width": "100%", "padding": "10px"}),
                    ], style={"flex": "1", "minWidth": "220px"}),
                    html.Div([
                        html.Label("Perfil"),
                        dcc.Dropdown(id="nuevo-perfil", options=[
                            {"label": "Consulta", "value": "consulta"},
                            {"label": "Administrador", "value": "administrador"},
                        ], value="consulta", clearable=False),
                    ], style={"width": "220px"}),
                ],
                style={"display": "flex", "gap": "14px", "flexWrap": "wrap", "alignItems": "end"},
            ),
            html.Button("Crear usuario", id="crear-usuario", n_clicks=0,
                        style={"marginTop": "14px", "background": ROJO, "color": "white", "border": 0, "padding": "10px 20px", "borderRadius": "6px"}),
            html.Div(id="usuarios-mensaje", style={"marginTop": "12px"}),
            html.H3("Usuarios registrados", style={"marginTop": "28px"}),
            html.Div(id="usuarios-tabla"),
            html.H3("Cambiar estado de una cuenta", style={"marginTop": "28px"}),
            html.Div([
                dcc.Dropdown(id="usuario-objetivo", options=[], placeholder="Seleccione un usuario", clearable=True, style={"minWidth": "260px", "flex": "1"}),
                dcc.Dropdown(id="usuario-nuevo-estado", options=[
                    {"label": "Activar", "value": "activar"},
                    {"label": "Desactivar", "value": "desactivar"},
                ], placeholder="Acción", clearable=True, style={"width": "180px"}),
                html.Button("Aplicar", id="aplicar-estado-usuario", n_clicks=0,
                            style={"background": "#344054", "color": "white", "border": 0, "padding": "10px 20px", "borderRadius": "6px"}),
                html.Button("Actualizar lista", id="refrescar-usuarios", n_clicks=0,
                            style={"background": "#667085", "color": "white", "border": 0, "padding": "10px 20px", "borderRadius": "6px"}),
            ], style={"display": "flex", "gap": "10px", "flexWrap": "wrap", "alignItems": "center"}),
        ],
        style={"padding": "20px", "maxWidth": "1200px", "margin": "0 auto"},
    )


# ---------------------------------------------------------------------
# Diseño de la aplicación
# ---------------------------------------------------------------------

def crear_tablero():
    return html.Div(
        [
            html.Div(
                [
                    html.Div(
                        [
                            html.Label("Periodo", style={"fontWeight": "600", "fontSize": "13px"}),
                            dcc.DatePickerRange(
                                id="filtro-periodo",
                                start_date=FECHA_INICIO_PREDETERMINADA,
                                end_date=FECHA_FIN_PREDETERMINADA,
                                min_date_allowed="2025-11-01",
                                max_date_allowed="2026-10-31",
                                display_format="DD/MM/YYYY",
                                start_date_placeholder_text="Fecha inicial",
                                end_date_placeholder_text="Fecha final",
                            ),
                        ],
                        style={"display": "flex", "flexDirection": "column", "gap": "6px"},
                    ),
                    html.Div(
                        [
                            html.Label("Zona de origen", style={"fontWeight": "600", "fontSize": "13px"}),
                            dcc.Dropdown(
                                id="filtro-zona",
                                options=[{"label": "Todas las zonas", "value": "Todas"}],
                                value="Todas",
                                clearable=False,
                                placeholder="Seleccione una zona",
                                style={"minWidth": "220px"},
                            ),
                        ],
                        style={"display": "flex", "flexDirection": "column", "gap": "6px", "minWidth": "220px"},
                    ),
                ],
                style={"display": "flex", "gap": "22px", "flexWrap": "wrap", "alignItems": "end", "marginBottom": "18px"},
            ),
            html.Div(id="estado-tablero", style={"marginBottom": "12px", "fontSize": "13px", "color": SECUNDARIO}),
            html.Div(
                id="tarjetas-indicadores",
                style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(175px, 1fr))", "gap": "12px", "marginBottom": "18px"},
            ),
            html.Div(
                [
                    panel(
                        "Solicitudes sin conductor por zona",
                        dcc.Graph(
                            id="grafica-zonas",
                            config={"displayModeBar": False},
                            responsive=True,
                            style={"height": "430px", "width": "100%"},
                        ),
                        "Seleccione una barra para consultar las solicitudes sin conductor de esa zona.",
                    ),
                    panel(
                        "Mapa de calor · zona y hora",
                        dcc.Graph(
                            id="grafica-calor",
                            config={"displayModeBar": False},
                            responsive=True,
                            style={"height": "430px", "width": "100%"},
                        ),
                        "Seleccione una celda para consultar todas las solicitudes de esa zona y hora.",
                    ),
                ],
                style={
                    "display": "grid",
                    "gridTemplateColumns": "repeat(auto-fit, minmax(min(100%, 480px), 1fr))",
                    "alignItems": "start",
                    "gap": "14px",
                    "marginBottom": "14px",
                },
            ),
            panel(
                "Evolución diaria de solicitudes sin conductor",
                dcc.Graph(
                    id="grafica-temporal",
                    config={"displayModeBar": False},
                    responsive=True,
                    style={"height": "340px", "width": "100%"},
                ),
                "Porcentaje diario dentro del periodo y zona seleccionados.",
            ),
            html.Div(
                id="panel-detalle",
                children=html.Div(
                    "Haga clic en una barra o celda de las gráficas para consultar el detalle.",
                    style={"color": SECUNDARIO, "padding": "18px"},
                ),
                style={"marginTop": "14px"},
            ),
        ],
        style={"padding": "18px", "maxWidth": "1500px", "margin": "0 auto"},
    )


def crear_pantalla_carga():
    return html.Div(
        [
            html.Div(
                [
                    html.Div(
                        [
                            dcc.Upload(
                                id="subida",
                                children=html.Div(["Arrastre aquí un archivo .xlsx o .csv o ", html.A("selecciónelo")]),
                                style={"border": "2px dashed #999", "padding": "28px", "textAlign": "center", "marginBottom": "10px", "borderRadius": "8px"},
                            ),
                            html.Div(id="nombre-archivo", style={"marginBottom": "8px", "color": TEXTO}),
                            dcc.Dropdown(id="tipo", options=TIPOS_OPC, placeholder="Tipo de archivo", clearable=False),
                            html.Button(
                                "Cargar archivo",
                                id="cargar",
                                n_clicks=0,
                                style={"marginTop": "10px", "background": ROJO, "color": "white", "border": 0, "padding": "9px 24px", "borderRadius": "5px", "cursor": "pointer"},
                            ),
                            html.Div("Orden requerido: zonas → conductores → conexiones y solicitudes.", style={"fontSize": "12px", "color": SECUNDARIO, "marginTop": "8px"}),
                        ],
                        style={"flex": "1", "minWidth": "280px"},
                    ),
                    html.Div(id="reporte", style={"flex": "1", "minWidth": "280px"}),
                ],
                style={"display": "flex", "gap": "24px", "flexWrap": "wrap", "padding": "18px"},
            ),
            html.Div(
                [
                    html.Div([html.H4("Motivos de rechazo"), html.Div(id="motivos")], style={"flex": "1", "minWidth": "280px"}),
                    html.Div([html.H4("Archivos aplicados · trazabilidad"), html.Div(id="aplicados")], style={"flex": "1", "minWidth": "280px"}),
                ],
                style={"display": "flex", "gap": "24px", "flexWrap": "wrap", "padding": "0 18px 18px"},
            ),
        ]
    )


app.layout = html.Div(
    [
        dcc.Location(id="url", refresh=True),
        html.Header(
            [
                html.Div(
                    [
                        html.Div("TL", style={"background": "white", "color": ROJO, "fontWeight": "800", "borderRadius": "7px", "padding": "8px 10px"}),
                        html.Div(
                            [
                                html.H1("Tarifa Libre", style={"margin": 0, "fontSize": "23px"}),
                                html.Div("Tablero de inteligencia de negocios · Grupo 5", style={"fontSize": "12px", "opacity": 0.85}),
                            ]
                        ),
                    ],
                    style={"display": "flex", "gap": "12px", "alignItems": "center"},
                ),
                html.Div(
                    [
                        html.Span(id="usuario-identidad", children="Sesión activa"),
                        html.Button(
                            "Cerrar sesión", id="cerrar-sesion", n_clicks=0,
                            style={"background": "white", "color": ROJO, "border": 0,
                                   "padding": "7px 10px", "borderRadius": "5px", "cursor": "pointer"},
                        ),
                    ],
                    id="usuario-sesion",
                    style={"fontSize": "12px", "background": "rgba(255,255,255,.13)",
                           "padding": "7px 10px", "borderRadius": "6px", "display": "flex",
                           "gap": "10px", "alignItems": "center"},
                ),
            ],
            style={"background": ROJO, "color": "white", "padding": "15px 20px", "display": "flex", "justifyContent": "space-between", "alignItems": "center", "gap": "12px", "flexWrap": "wrap"},
        ),
        dcc.Tabs(
            id="pestanas",
            value="tablero",
            children=[
                dcc.Tab(label="Tablero de operaciones", value="tablero"),
                dcc.Tab(label="Carga de datos", value="carga", id="tab-carga"),
                dcc.Tab(label="Usuarios", value="usuarios", id="tab-usuarios"),
            ],
        ),
        html.Div(id="contenedor-tablero", children=crear_tablero()),
        html.Div(id="contenedor-carga", children=crear_pantalla_carga(), style={"display": "none", "background": FONDO, "minHeight": "70vh"}),
        html.Div(id="contenedor-usuarios", children=crear_pantalla_usuarios(), style={"display": "none", "background": FONDO, "minHeight": "70vh"}),
        html.Footer(
            "Tarifa Libre · Datos del cliente: noviembre de 2025 a octubre de 2026",
            style={"padding": "14px 20px", "textAlign": "center", "fontSize": "11px", "color": SECUNDARIO},
        ),
    ],
    style={"fontFamily": "Arial, sans-serif", "background": FONDO, "minHeight": "100vh", "color": TEXTO},
)


# ---------------------------------------------------------------------
# Navegación y carga de zonas
# ---------------------------------------------------------------------

@app.callback(
    Output("contenedor-tablero", "style"),
    Output("contenedor-carga", "style"),
    Output("contenedor-usuarios", "style"),
    Output("filtro-zona", "options"),
    Output("tab-carga", "style"),
    Output("tab-usuarios", "style"),
    Output("usuario-identidad", "children"),
    Input("pestanas", "value"),
)
def cambiar_pestana(pestana):
    administrador = es_administrador(current_user)
    if not administrador and pestana in ("carga", "usuarios"):
        pestana = "tablero"

    mostrar_tablero = pestana == "tablero"
    mostrar_carga = pestana == "carga" and administrador
    mostrar_usuarios = pestana == "usuarios" and administrador

    estilo_tablero = {"display": "block" if mostrar_tablero else "none"}
    estilo_carga = {"display": "block" if mostrar_carga else "none", "background": FONDO, "minHeight": "70vh"}
    estilo_usuarios = {"display": "block" if mostrar_usuarios else "none", "background": FONDO, "minHeight": "70vh"}

    estilo_tab_admin = {} if administrador else {"display": "none"}
    opciones = [{"label": "Todas las zonas", "value": "Todas"}]
    try:
        opciones.extend(
            {"label": f"{codigo} · {nombre}", "value": codigo}
            for codigo, nombre in consultar_zonas()
        )
    except Exception:
        pass

    etiqueta = f"{current_user.nombre} · {current_user.perfil}"

    return (estilo_tablero, estilo_carga, estilo_usuarios, opciones,
            estilo_tab_admin, estilo_tab_admin, etiqueta)


@app.callback(
    Output("url", "pathname"),
    Input("cerrar-sesion", "n_clicks"),
    prevent_initial_call=True,
)
def cerrar_sesion(n_clicks):
    if n_clicks:
        logout_user()
        return "/login"
    return "/"


# ---------------------------------------------------------------------
# Actualización de tarjetas y gráficas con los filtros
# ---------------------------------------------------------------------

@app.callback(
    Output("tarjetas-indicadores", "children"),
    Output("grafica-zonas", "figure"),
    Output("grafica-calor", "figure"),
    Output("grafica-temporal", "figure"),
    Output("estado-tablero", "children"),
    Input("filtro-periodo", "start_date"),
    Input("filtro-periodo", "end_date"),
    Input("filtro-zona", "value"),
)
def actualizar_tablero(fecha_inicio, fecha_fin, zona):
    try:
        filtros = normalizar_filtros(fecha_inicio, fecha_fin, zona)
        if filtros["fecha_inicio"] is None or filtros["fecha_fin"] is None:
            raise ValueError("Seleccione una fecha inicial y una fecha final.")

        conn = carga.conectar()
        try:
            resultados = calcular_todos(conn, fecha_inicio, fecha_fin, zona)
            filas_zona = consultar_solicitudes_por_zona(conn, fecha_inicio, fecha_fin, zona)
            filas_calor = consultar_solicitudes_por_zona_hora(conn, fecha_inicio, fecha_fin, zona)
            filas_tiempo = consultar_evolucion_diaria(conn, fecha_inicio, fecha_fin, zona)
        finally:
            conn.close()

        tarjetas = [tarjeta_indicador(resultados[nombre]) for nombre in INDICADORES]
        figura_zona = construir_grafica_zonas(filas_zona)
        figura_calor = construir_mapa_calor(filas_calor)
        figura_tiempo = construir_grafica_temporal(filas_tiempo)

        texto_zona = "Todas las zonas" if not filtros["zona"] else filtros["zona"]
        estado = (
            f"Datos consultados: {fecha_inicio} a {fecha_fin} · {texto_zona}. "
            f"Los indicadores y gráficas se recalculan con los filtros seleccionados."
        )
        return tarjetas, figura_zona, figura_calor, figura_tiempo, estado

    except Exception as error:
        mensaje = f"No fue posible actualizar el tablero: {error}"
        return [], figura_vacia(mensaje), figura_vacia(mensaje), figura_vacia(mensaje), mensaje


# ---------------------------------------------------------------------
# Detalle interactivo: clic en una barra o celda
# ---------------------------------------------------------------------

@app.callback(
    Output("panel-detalle", "children"),
    Input("grafica-zonas", "clickData"),
    Input("grafica-calor", "clickData"),
    Input("filtro-periodo", "start_date"),
    Input("filtro-periodo", "end_date"),
    Input("filtro-zona", "value"),
)
def mostrar_detalle(click_zona, click_calor, fecha_inicio, fecha_fin, zona_filtro):
    disparador = callback_context.triggered[0]["prop_id"].split(".")[0] if callback_context.triggered else ""

    if disparador not in ("grafica-zonas", "grafica-calor"):
        return html.Div(
            "Haga clic en una barra o celda de las gráficas para consultar los registros de PostgreSQL.",
            style={"color": SECUNDARIO, "padding": "18px"},
        )

    try:
        conn = carga.conectar()
        try:
            if disparador == "grafica-zonas":
                if not click_zona or not click_zona.get("points"):
                    return "Seleccione una barra para ver el detalle."
                punto = click_zona["points"][0]
                codigo = str(punto.get("y", "")).upper()
                if not codigo.startswith("Z"):
                    custom = punto.get("customdata") or []
                    codigo = str(custom[0]).upper() if custom else ""
                filas = obtener_detalle_por_zona(conn, fecha_inicio, fecha_fin, codigo)
                titulo = f"Detalle de solicitudes sin conductor · {codigo}"
                encabezados = list(filas[0].keys()) if filas else []
                datos = [[fila.get(campo) for campo in encabezados] for fila in filas[:100]]
                nota = f"Se encontraron {len(filas):,} registros. "
                if len(filas) > 100:
                    nota += "Se muestran los primeros 100 para mantener la interfaz ágil."
            else:
                if not click_calor or not click_calor.get("points"):
                    return "Seleccione una celda para ver el detalle."
                punto = click_calor["points"][0]
                codigo = str(punto.get("y", "")).upper()
                hora = int(punto.get("x"))
                filas = obtener_detalle_por_zona_hora(conn, fecha_inicio, fecha_fin, codigo, hora)
                titulo = f"Detalle · {codigo} · {hora:02d}:00 a {hora:02d}:59"
                encabezados = list(filas[0].keys()) if filas else []
                datos = [[fila.get(campo) for campo in encabezados] for fila in filas[:100]]
                sin_conductor = sum(fila.get("estado") == "Sin conductor" for fila in filas)
                nota = f"{len(filas):,} solicitudes totales; {sin_conductor:,} sin conductor. "
                if len(filas) > 100:
                    nota += "Se muestran los primeros 100 para mantener la interfaz ágil."
        finally:
            conn.close()

        contenido = tabla(encabezados, datos) if datos else html.P("No se encontraron registros para la selección.")
        return panel(titulo, contenido, nota)

    except Exception as error:
        return html.Div(
            f"No fue posible consultar el detalle: {error}",
            style={"color": "#b42318", "padding": "15px"},
        )


# ---------------------------------------------------------------------
# Interacciones de la pantalla de carga (conservadas del Momento 2)
# ---------------------------------------------------------------------

@app.callback(
    Output("nombre-archivo", "children"),
    Output("tipo", "value"),
    Input("subida", "filename"),
    prevent_initial_call=True,
)
def al_elegir(nombre):
    if not nombre:
        return "", None
    return f"Archivo seleccionado: {nombre}", detectar_tipo(nombre)


@app.callback(
    Output("reporte", "children"),
    Output("motivos", "children"),
    Output("aplicados", "children"),
    Input("cargar", "n_clicks"),
    State("subida", "contents"),
    State("subida", "filename"),
    State("tipo", "value"),
)
def al_cargar(clics, contenido, nombre, tipo):
    if not es_administrador(current_user):
        return html.Div("Acceso denegado: solo el administrador puede cargar archivos.", style={"color": "crimson"}), "", ""

    try:
        aplicados = archivos_aplicados()
    except Exception as error:
        return html.Div(f"No hay conexión con la base de datos: {error}", style={"color": "crimson"}), "", ""

    if not clics:
        return "", "", aplicados

    if not contenido or not tipo:
        return html.Div("Elija un archivo y su tipo.", style={"color": "crimson"}), "", aplicados

    try:
        datos = base64.b64decode(contenido.split(",", 1)[1])
        conn = carga.conectar()
        try:
            resultado = carga.cargar(conn, datos, nombre, tipo, id_usuario=current_user.id_usuario)
            rechazos = carga.filas_rechazadas(conn, resultado["id_carga"], limite=15)
        finally:
            conn.close()
    except ErrorArchivo as error:
        return html.Div(str(error), style={"color": "crimson"}), "", aplicados
    except Exception as error:
        return html.Div(f"La carga falló: {error}", style={"color": "crimson"}), "", aplicados

    reporte = html.Div(
        [
            html.B(f"Archivo: {resultado['archivo']}"),
            html.Div(
                [
                    tarjeta_carga(resultado["leidas"], "Leídas", "#333333"),
                    tarjeta_carga(resultado["cargadas"], "Cargadas", "#2e8b57"),
                    tarjeta_carga(resultado["rechazadas"], "Rechazadas", "#c0392b"),
                ],
                style={"display": "flex", "flexWrap": "wrap", "gap": "12px", "marginTop": "10px"},
            ),
        ],
        style={"background": BLANCO, "padding": "14px", "borderRadius": "8px"},
    )
    motivos = html.Div(
        [
            tabla(["Motivo", "Filas"], resultado["motivos"]) if resultado["motivos"] else "Ninguna fila rechazada.",
            html.H5("Primeras filas rechazadas"),
            tabla(["Fila", "Columna", "Valor", "Motivo"], rechazos) if rechazos else "",
        ]
    )
    return reporte, motivos, archivos_aplicados()


# ---------------------------------------------------------------------
# Gestión de usuarios: operaciones exclusivas del administrador
# ---------------------------------------------------------------------

@app.callback(
    Output("usuarios-tabla", "children"),
    Output("usuarios-mensaje", "children"),
    Output("usuario-objetivo", "options"),
    Input("crear-usuario", "n_clicks"),
    Input("aplicar-estado-usuario", "n_clicks"),
    Input("refrescar-usuarios", "n_clicks"),
    State("nuevo-nombre", "value"),
    State("nuevo-correo", "value"),
    State("nuevo-clave", "value"),
    State("nuevo-perfil", "value"),
    State("usuario-objetivo", "value"),
    State("usuario-nuevo-estado", "value"),
)
def gestionar_usuarios(n_crear, n_estado, n_refrescar, nombre, correo, clave, perfil, objetivo, accion):
    if not es_administrador(current_user):
        return "", html.Span("Acceso denegado.", style={"color": "crimson"}), []

    disparador = callback_context.triggered_id
    mensaje = ""
    conn = carga.conectar()
    try:
        if disparador == "crear-usuario":
            try:
                usuario = crear_usuario(conn, nombre or "", correo or "", clave or "", perfil or "consulta")
                mensaje = html.Span(
                    f"Usuario creado correctamente: {usuario.correo}",
                    style={"color": "#16834a", "fontWeight": "600"},
                )
            except Exception as error:
                conn.rollback()
                texto = str(error)
                if "unique" in texto.lower() or "duplicate" in texto.lower():
                    texto = "Ya existe una cuenta con ese correo."
                mensaje = html.Span(f"No se pudo crear el usuario: {texto}", style={"color": "#b42318"})

        elif disparador == "aplicar-estado-usuario":
            try:
                if objetivo is None or accion not in ("activar", "desactivar"):
                    raise ValueError("Seleccione un usuario y una acción.")
                cambiar_estado_usuario(
                    conn,
                    id_usuario=objetivo,
                    activo=(accion == "activar"),
                    actor_id=current_user.id_usuario,
                )
                mensaje = html.Span("Estado del usuario actualizado.", style={"color": "#16834a", "fontWeight": "600"})
            except Exception as error:
                conn.rollback()
                mensaje = html.Span(f"No se pudo cambiar el estado: {error}", style={"color": "#b42318"})

        usuarios = listar_usuarios(conn)
        filas = [
            (u.id_usuario, u.nombre, u.correo, u.perfil, "Activo" if u.activo else "Inactivo")
            for u in usuarios
        ]
        opciones = [
            {"label": f"{u.nombre} · {u.perfil} · {'activo' if u.activo else 'inactivo'}", "value": u.id_usuario}
            for u in usuarios
        ]
        return tabla(["ID", "Nombre", "Correo", "Perfil", "Estado"], filas), mensaje, opciones
    finally:
        conn.close()


@app.callback(
    Output("crear-usuario", "disabled"),
    Output("aplicar-estado-usuario", "disabled"),
    Input("pestanas", "value"),
)
def proteger_controles_administrativos(_pestana):
    autorizado = es_administrador(current_user)
    return (not autorizado, not autorizado)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=8050,
        debug=False
    )
