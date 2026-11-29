"""Pantalla de carga (Momento 2): subir un archivo y ver el reporte.

Ejecutar:  python app_carga.py   ->  http://127.0.0.1:8050
Necesita el archivo .env con los datos de la base (ver .env.ejemplo).
El inicio de sesión y los perfiles (administrador / consulta) llegan en el Momento 3.
"""
import base64

from dash import Dash, Input, Output, State, dcc, html

import carga
from lectura import ErrorArchivo, detectar_tipo

TIPOS_OPC = [
    {"label": "1. Zonas (zonas.csv)", "value": "zonas"},
    {"label": "2. Conductores", "value": "conductores"},
    {"label": "3. Conexiones de conductores", "value": "conexiones"},
    {"label": "4. Solicitudes de viaje", "value": "solicitudes"},
]
ROJO = "#8b0000"

app = Dash(__name__, title="Tarifa Libre · Cargar datos")
server = app.server


def tabla(encabezados, filas, max_filas=None):
    filas = filas[:max_filas] if max_filas else filas
    return html.Table(
        [html.Thead(html.Tr([html.Th(h, style={"background": ROJO, "color": "white",
                                               "padding": "4px 8px", "textAlign": "left"})
                             for h in encabezados])),
         html.Tbody([html.Tr([html.Td(str(c), style={"padding": "3px 8px",
                                                     "borderBottom": "1px solid #ddd"})
                              for c in fila]) for fila in filas])],
        style={"borderCollapse": "collapse", "width": "100%", "fontSize": "14px"})


def tarjeta(valor, etiqueta, color):
    return html.Div([html.Div(f"{valor:,}".replace(",", "."),
                              style={"fontSize": "34px", "fontWeight": "bold", "color": color}),
                     html.Div(etiqueta, style={"color": "#666"})],
                    style={"flex": "1", "textAlign": "center"})


def archivos_aplicados():
    conn = carga.conectar()
    try:
        filas = [(n, f.strftime("%d/%m/%Y %H:%M"), f"{le:,}".replace(",", "."),
                  f"{ca:,}".replace(",", "."), f"{re_:,}".replace(",", "."))
                 for _, n, f, le, ca, re_ in carga.listar_archivos(conn)]
    finally:
        conn.close()
    return tabla(["Archivo", "Cargado", "Leídas", "Cargadas", "Rechazadas"], filas)


app.layout = html.Div([
    html.H2("Tarifa Libre · Cargar datos",
            style={"background": ROJO, "color": "white", "padding": "12px 16px", "margin": 0}),
    html.Div([
        html.Div([
            dcc.Upload(id="subida", children=html.Div(
                ["Arrastre aquí un archivo .xlsx o .csv o ", html.A("selecciónelo")]),
                style={"border": "2px dashed #999", "padding": "28px", "textAlign": "center",
                       "marginBottom": "10px"}),
            html.Div(id="nombre-archivo", style={"marginBottom": "8px", "color": "#444"}),
            dcc.Dropdown(id="tipo", options=TIPOS_OPC, placeholder="Tipo de archivo",
                         clearable=False),
            html.Button("Cargar", id="cargar", n_clicks=0,
                        style={"marginTop": "10px", "background": ROJO, "color": "white",
                               "border": 0, "padding": "8px 24px"}),
            html.Div("Cargue en este orden: zonas → conductores → conexiones y solicitudes.",
                     style={"fontSize": "12px", "color": "#666", "marginTop": "6px"}),
        ], style={"flex": "1", "minWidth": "280px"}),
        html.Div(id="reporte", style={"flex": "1", "minWidth": "280px"}),
    ], style={"display": "flex", "gap": "24px", "flexWrap": "wrap", "padding": "16px"}),
    html.Div([
        html.Div([html.H4("Motivos de rechazo de este archivo"), html.Div(id="motivos")],
                 style={"flex": "1", "minWidth": "280px"}),
        html.Div([html.H4("Archivos aplicados (trazabilidad)"),
                  html.Div(id="aplicados")], style={"flex": "1", "minWidth": "280px"}),
    ], style={"display": "flex", "gap": "24px", "flexWrap": "wrap", "padding": "0 16px 16px"}),
], style={"fontFamily": "Arial, sans-serif", "background": "#f6f6f6", "minHeight": "100vh"})


@app.callback(Output("nombre-archivo", "children"), Output("tipo", "value"),
              Input("subida", "filename"), prevent_initial_call=True)
def al_elegir(nombre):
    if not nombre:
        return "", None
    return f"Archivo seleccionado: {nombre}", detectar_tipo(nombre)


@app.callback(Output("reporte", "children"), Output("motivos", "children"),
              Output("aplicados", "children"),
              Input("cargar", "n_clicks"), State("subida", "contents"),
              State("subida", "filename"), State("tipo", "value"))
def al_cargar(clics, contenido, nombre, tipo):
    try:
        aplicados = archivos_aplicados()
    except Exception as e:  # base sin conexión
        return html.Div(f"No hay conexión con la base de datos: {e}", style={"color": "crimson"}), "", ""
    if not clics:
        return "", "", aplicados
    if not contenido or not tipo:
        return html.Div("Elija un archivo y su tipo.", style={"color": "crimson"}), "", aplicados
    datos = base64.b64decode(contenido.split(",", 1)[1])
    conn = carga.conectar()
    try:
        r = carga.cargar(conn, datos, nombre, tipo)
        rechazos = carga.filas_rechazadas(conn, r["id_carga"], limite=15)
    except ErrorArchivo as e:
        return html.Div(str(e), style={"color": "crimson"}), "", aplicados
    except Exception as e:
        return html.Div(f"La carga falló y no se guardó nada: {e}", style={"color": "crimson"}), "", aplicados
    finally:
        conn.close()
    reporte = html.Div([
        html.B(f"Archivo: {r['archivo']}"),
        html.Div([tarjeta(r["leidas"], "Leídas", "#333"),
                  tarjeta(r["cargadas"], "Cargadas", "#2e8b57"),
                  tarjeta(r["rechazadas"], "Rechazadas", "#c0392b")],
                 style={"display": "flex", "marginTop": "8px"}),
    ], style={"background": "white", "padding": "12px"})
    motivos = html.Div([
        tabla(["Motivo", "Filas"], r["motivos"]) if r["motivos"] else "Ninguna fila rechazada.",
        html.H5("Primeras filas rechazadas"),
        tabla(["Fila", "Columna", "Valor", "Motivo"], rechazos) if rechazos else "",
    ])
    return reporte, motivos, archivos_aplicados()


if __name__ == "__main__":
    app.run(debug=True)
