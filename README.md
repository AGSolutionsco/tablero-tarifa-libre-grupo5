# Tablero de inteligencia de negocios — Tarifa Libre

Universidad Autónoma del Caribe  
Facultad de Ingeniería  
Asignatura: Inteligencia de Negocios  
Docente: José Antonio Crespo Epiayú (GitHub: `jacrespoe`)  
Grupo: 5  
Cliente: Tarifa Libre (cliente 3, sector movilidad)

**Repositorio:** https://github.com/AGSolutionsco/tablero-tarifa-libre-grupo5.git

## Objetivo

Construir un tablero web que le permita al gerente de operaciones de la ciudad ver, con los datos del cliente, dónde falta oferta de conductores y si la tarifa sugerida se aleja de la tarifa que termina acordándose.

El tablero todavía no está programado ni publicado. Este repositorio arranca con el Momento 1: cliente, indicadores, diseño de la base de datos, diagrama y boceto.

## Pregunta de negocio

¿En qué zonas y horarios dar incentivos para que haya conductores, y cómo ajustar la tarifa sugerida?

La persona que decide es el gerente de operaciones de la ciudad. La ficha dice que mira el tablero cada semana, con revisión diaria de los fines de semana.

## Integrantes

| Rol | Nombre | Programa | Código | Correo | GitHub |
| --- | --- | --- | --- | --- | --- |
| Líder de proyecto y analista de negocio | Carlos Alberto Galviz Seni | No suministrado | 102110097 | Carlos.galviz@uac.edu.co | Carlosgalvizs |
| Ingeniero de datos | Jesús Viloria | Ingeniería de Sistemas | 92310281 | jesus.viloria1@uac.edu.co | jesusv76 |
| Desarrollador de la lógica | José Carlos Vargas | Ingeniería de Sistemas | 91520928 | jose.vargas47@uac.edu.co | jkarvar |
| Desarrollador de pantallas | Armando Guerra | Ingeniería de Sistemas | 92310227 | armando.guerra1@uac.edu.co | AGSolutionsco |
| Responsable de calidad y despliegue | Adela García Pautt | No suministrado | 102320006 | Adela.garcia@uac.edu.co | PENDIENTE |

Carlos Alberto Galviz Seni queda como líder porque el grupo ya lo había confirmado en ese rol. El usuario de GitHub de Adela García Pautt no fue entregado: no se inventó.

## Tecnologías previstas

Son las de la guía del curso. Todavía no hay aplicación funcionando.

- Python y Dash, para las pantallas.
- PostgreSQL, para los datos ya revisados y los usuarios.
- GitHub, para el código del grupo.
- Docker, para publicar igual en el computador y en el servidor del curso.
- pandas y openpyxl, para leer los archivos del cliente en el Momento 2.

## Estructura del repositorio

```text
tablero-tarifa-libre-grupo5/
├── documentos/
│   ├── Proyecto_BI_Grupo5_Momento1.docx
│   └── Proyecto_BI_Grupo5_Momento1.pdf
├── docs/
│   ├── diagrama_base_de_datos.png
│   ├── diagrama_base_de_datos.pdf
│   └── boceto_tablero.png
├── analisis/
│   ├── informe_analisis_datos.md
│   └── VERIFICACION_FINAL.md
├── datos/
│   └── README.md
├── esquema.sql
├── .env.ejemplo
├── .gitignore
└── README.md
```

`esquema.sql` traduce el diseño del Momento 1 a PostgreSQL. Todavía no está ejecutado en el servidor del curso: eso es del Momento 2.

## Documentación de este momento

- `documentos/Proyecto_BI_Grupo5_Momento1.docx`: guía oficial diligenciada.
- `documentos/Proyecto_BI_Grupo5_Momento1.pdf`: la misma entrega para el miércoles.
- `docs/diagrama_base_de_datos.png` y `.pdf`: modelo relacional.
- `docs/boceto_tablero.png`: pantalla principal en computador y en celular. No trae cifras del cliente.
- `analisis/informe_analisis_datos.md`: inspección de los cuatro archivos, sin limpiarlos.
- `analisis/VERIFICACION_FINAL.md`: revisión de este Momento 1.

## Estado actual

Momento 1 documentado. Se revisó el ejemplo resuelto del Momento 2 (Arepa Dorada) solo para nivel de detalle; no se copió.

El repositorio remoto ya existe. Todavía no está hecho:

- Confirmar invitaciones a los cinco integrantes y al docente `jacrespoe`.
- Un commit propio de cada integrante.
- La base de datos en el servidor.
- La carga de archivos.
- El tablero programado.
- La dirección pública del tablero. La asigna el docente desde el Momento 2.

## Próximas etapas

1. Invitar a los integrantes y a `jacrespoe` si aún faltan.
2. Momento 2: crear PostgreSQL y cargar los archivos, rechazando lo que no cumpla las reglas, sin corregir los Excel a mano.
3. Momento 3: calcular los seis indicadores, filtros, detalle con clic, inicio de sesión y la vista de celular.
4. Momento 4: pruebas automáticas, validación con el cliente y documentación al día.

## Invitaciones y commits

1. En GitHub → Settings → Collaborators, invitar a:
   - Carlosgalvizs
   - jesusv76
   - jkarvar
   - AGSolutionsco (dueño del repo)
   - Adela García Pautt, cuando exista su usuario
   - Docente: `jacrespoe`
2. Cada integrante hace, con su propia cuenta, al menos un cambio y su commit. Un commit hecho por otra persona no cuenta como aporte de quien no lo hizo.

Nombre del archivo PDF para EXIA, cuando el líder lo entregue: `Proyecto_BI_Grupo5_Momento1.pdf`.
