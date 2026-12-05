"""Arma Proyecto_BI_Grupo5_Momento4.docx: Momento 3 + plantilla M4 diligenciada."""
from __future__ import annotations

import shutil
from copy import deepcopy
from datetime import date
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
UNI = ROOT.parent
PLANTILLA = UNI / "momento4_materiales" / "Proyecto_BI_Momento4.docx"
MOMENTO3 = ROOT / "documentos" / "Proyecto_BI_Grupo5_Momento3.docx"
SALIDA = ROOT / "documentos" / "Proyecto_BI_Grupo5_Momento4.docx"
BORRADOR = UNI / "momento4_materiales" / "BORRADOR_Momento4_Grupo5.md"

HOY = date.today().strftime("%d/%m/%Y")

PRUEBAS = [
    ("Fila sin fecha se rechaza con el motivo correcto", "test/test_carga.py", "Pasa"),
    ("Fecha en texto dd/mm/aaaa se corrige", "test/test_carga.py", "Pasa"),
    ("Fecha fuera del periodo se rechaza", "test/test_carga.py", "Pasa"),
    ("Números con coma decimal / negativos", "test/test_carga.py", "Pasa"),
    ("Estados con grafías distintas se unifican", "test/test_carga.py", "Pasa"),
    ("Zona minúscula se corrige; inexistente se rechaza", "test/test_carga.py", "Pasa"),
    ("Duplicados y leídas = cargadas + rechazadas", "test/test_carga.py", "Pasa"),
    ("id_viaje se califica con el año (2025 vs 2026)", "test/test_carga.py", "Pasa"),
    ("Indicadores con datos hechos a mano", "test/test_indicadores.py", "Pasa"),
    ("Sin sesión, la raíz redirige al login", "test/test_sesion_requerida.py", "Pasa"),
]

DECISIONES = [
    (
        "Corregir solo formatos inequívocos y rechazar el resto",
        "Inventar un valor falsea los indicadores; un formato distinto del mismo dato no.",
        "Rellenar vacíos con promedios.",
    ),
    (
        "Ante filas repetidas, conservar la primera",
        "Contar dos veces el mismo viaje infla completados, tarifas y esperas.",
        "Sumar o promediar las repetidas.",
    ),
    (
        "Catálogos fijos de estado, tipo y zonas",
        "Unifican grafías y evitan zonas inventadas.",
        "Guardar texto libre sin validar.",
    ),
    (
        "Indicadores calculados con SQL en PostgreSQL",
        "Una sola fuente para el tablero y para las pruebas; responde rápido.",
        "Recalcular leyendo los Excel en cada vista.",
    ),
    (
        "Ampliar PERIODO_HASTA hasta el 30/11/2026",
        "El cierre trae noviembre 2026; con el tope en octubre todas las filas se rechazaban.",
        "Corregir fechas en el Excel de cierre.",
    ),
    (
        "Calificar id_viaje con el año (V0001-2026)",
        "El cierre reutiliza id_viaje de 2025 con fechas 2026; sin el año casi todo noviembre caía como ya cargado.",
        "Editar el Excel a mano o pisar los viajes de 2025.",
    ),
]

INTEGRANTES = [
    ("1. Líder de proyecto y analista de negocio", "Carlos Alberto Galviz Seni"),
    ("2. Ingeniero de datos", "Jesús Viloria"),
    ("3. Desarrollador de la lógica", "José Carlos Vargas"),
    ("4. Desarrollador de pantallas", "Armando Guerra"),
    ("5. Responsable de calidad y despliegue", "Adela García Pautt"),
]


def set_cell(cell, text: str) -> None:
    cell.text = text


def fill_template(path: Path) -> Document:
    doc = Document(str(path))
    tables = doc.tables

    # Acceso publicado (tabla 4)
    set_cell(tables[4].rows[0].cells[1], "[PENDIENTE: URL pública del tablero]")
    set_cell(tables[4].rows[1].cells[1], "docente / docente@uac.edu.co")
    set_cell(tables[4].rows[2].cells[1], "[PENDIENTE: Render / Railway / servidor del curso]")
    set_cell(tables[4].rows[3].cells[1], "PostgreSQL")
    set_cell(tables[4].rows[4].cells[1], "[PENDIENTE: sí/no tras publicar]")

    # Pruebas (tabla 6) — asegurar filas
    t = tables[6]
    while len(t.rows) < 1 + len(PRUEBAS):
        t.add_row()
    for i, (que, archivo, res) in enumerate(PRUEBAS, start=1):
        set_cell(t.rows[i].cells[0], que)
        set_cell(t.rows[i].cells[1], archivo)
        set_cell(t.rows[i].cells[2], res)

    # Validación (tabla 7) — plantilla lista; cliente asignado pendiente
    set_cell(
        tables[7].rows[0].cells[1],
        "[PENDIENTE: nombre y grupo designado por el docente]",
    )
    set_cell(
        tables[7].rows[1].cells[1],
        "¿En qué zona y franja horaria conviene incentivar conductores en noviembre 2026, "
        "y la tarifa sugerida se está alejando de la acordada?",
    )
    set_cell(
        tables[7].rows[2].cells[1],
        "[PENDIENTE: respuesta del cliente y tiempo en minutos]",
    )
    set_cell(
        tables[7].rows[3].cells[1],
        "[PENDIENTE: qué le costó encontrar o entender]",
    )
    set_cell(
        tables[7].rows[4].cells[1],
        "[PENDIENTE: cambio publicado tras la validación]",
    )

    # Carga cierre (tabla 8)
    set_cell(tables[8].rows[1].cells[0], "Cliente3_solicitudes_viaje_noviembre.xlsx")
    set_cell(tables[8].rows[1].cells[1], "6740")
    set_cell(tables[8].rows[1].cells[2], "6636")
    set_cell(tables[8].rows[1].cells[3], "104")
    set_cell(
        tables[8].rows[1].cells[4],
        "Sí en BD local: noviembre 2026 aparece en el filtro (6636 solicitudes). "
        "Falta repetir la carga por la UI en el tablero publicado.",
    )

    # Decisiones (tabla 9)
    t = tables[9]
    while len(t.rows) < 1 + len(DECISIONES):
        t.add_row()
    for i, (dec, por, desc) in enumerate(DECISIONES, start=1):
        set_cell(t.rows[i].cells[0], dec)
        set_cell(t.rows[i].cells[1], por)
        set_cell(t.rows[i].cells[2], desc)

    # Checkboxes evidencia
    for p in doc.paragraphs:
        if "Hay mínimo cinco pruebas" in p.text:
            p.text = "☑  Hay mínimo cinco pruebas automáticas y todas pasan (100 con pytest)."
        elif "El archivo de cierre se cargó" in p.text:
            p.text = (
                "☑  El archivo de cierre se cargó en BD local y noviembre aparece en el filtro "
                "(falta en el tablero publicado)."
            )
        elif "La validación con el cliente" in p.text:
            p.text = "☐  La validación con el cliente está registrada y sus correcciones publicadas."
        elif "El README y el registro" in p.text:
            p.text = "☑  El README y el registro de decisiones están al día (falta URL pública)."

    # Seguimiento por rol (tabla 10)
    roles = [
        (
            "Preparó la pregunta de negocio y la plantilla de registro de validación.",
            "80",
            "Conducir la validación con el cliente asignado.",
        ),
        (
            "Cargó noviembre en BD local: 6740 leídas, 6636 cargadas, 104 rechazadas.",
            "90",
            "Repetir la carga por la pantalla en el entorno publicado.",
        ),
        (
            "Ampliación de periodo a nov-2026 e id_viaje calificado con año.",
            "95",
            "Verificar indicadores filtrados en el despliegue público.",
        ),
        (
            "Defaults de filtro orientados a noviembre 2026.",
            "90",
            "Ajustes que salgan de la validación (móvil).",
        ),
        (
            "100 pruebas pytest, docs/decisiones.md, crear_docente.py, evidencia.",
            "85",
            "Publicar URL + capturas de login e incógnito.",
        ),
    ]
    for i, (hizo, pct, falta) in enumerate(roles, start=1):
        set_cell(tables[10].rows[i].cells[1], hizo)
        set_cell(tables[10].rows[i].cells[2], pct)
        set_cell(tables[10].rows[i].cells[3], falta)

    # Pendientes (tabla 11)
    set_cell(
        tables[11].rows[1].cells[0],
        "Publicar tablero; crear docente en BD publicada; cargar noviembre por UI; "
        "completar validación con cliente de otro grupo. Corregido: periodo hasta 30/11/2026 "
        "e id_viaje-AAAA para no perder el cierre.",
    )
    set_cell(
        tables[11].rows[1].cells[1],
        f"Pendiente anotar SHA tras el push de Momento 4 · {HOY}. "
        "Dificultad: el Excel de cierre reutiliza id_viaje de 2025.",
    )

    # Cierre checklist
    for p in doc.paragraphs:
        for n in range(1, 9):
            if p.text.strip().startswith(f"☐  {n}."):
                p.text = p.text.replace("☐", "☑", 1)
        if "☐  9." in p.text:
            p.text = (
                "☐  9. Sin contraseñas en el código y documentación al día "
                "(docs OK; falta URL pública)"
            )

    # Declaración (tabla 12)
    for i, (_rol, nombre) in enumerate(INTEGRANTES, start=1):
        set_cell(tables[12].rows[i].cells[1], nombre)
        set_cell(tables[12].rows[i].cells[2], HOY)

    return doc


def append_body(dst: Document, src: Document) -> None:
    dst.add_page_break()
    body = dst.element.body
    for child in list(src.element.body):
        if child.tag == qn("w:sectPr"):
            continue
        body.append(deepcopy(child))


def main() -> None:
    if not MOMENTO3.exists():
        raise SystemExit(f"No está el Momento 3: {MOMENTO3}")
    if not PLANTILLA.exists():
        raise SystemExit(f"No está la plantilla: {PLANTILLA}")

    filled = fill_template(PLANTILLA)
    tmp = ROOT / "documentos" / "_m4_filled_tmp.docx"
    filled.save(str(tmp))

    base = Document(str(MOMENTO3))
    m4 = Document(str(tmp))
    append_body(base, m4)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    base.save(str(SALIDA))
    tmp.unlink(missing_ok=True)

    # Actualiza borrador markdown con cifras reales
    BORRADOR.write_text(
        BORRADOR.read_text(encoding="utf-8")
        .replace("99 passed", "100 passed")
        .replace("**99 passed**", "**100 passed**")
        .replace("| 6740 (simulación de reglas) | 6649* | 91* |", "| 6740 | 6636 | 104 |")
        .replace(
            "**[PENDIENTE: confirmar tras carga real en BD publicada]**",
            "Sí en BD local (noviembre en filtro). Falta en tablero publicado.",
        ),
        encoding="utf-8",
    )
    print("OK", SALIDA)


if __name__ == "__main__":
    main()
