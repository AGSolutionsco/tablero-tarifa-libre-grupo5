# Verificación final — Momento 1, Grupo 5, Tarifa Libre

Fecha de la revisión: 26 de noviembre de 2026.

El ejemplo resuelto del Momento 1 de Alimentos Arepa Dorada no estaba entre los archivos entregados. Sí se revisó `Ejemplo_resuelto_Momento2 (1).pdf` (Arepa Dorada, 5 páginas): sirve de modelo de forma y detalle para la carga, no se copió. El Momento 1 de Tarifa Libre se basó en la guía oficial y en la ficha del cliente. Tras esa lectura, el diseño de tablas se reforzó con NOT NULL, REFERENCES, CHECK y UNIQUE previstos para el Momento 2.

## Archivos analizados

Los originales no se modificaron y no se copiaron a esta carpeta.

| Archivo | Filas | Columnas |
| --- | --- | --- |
| `zonas.csv` | 12 de datos | 3: `cod_zona`, `zona`, `municipio` |
| `conductores.xlsx` | 303 de datos | 5: `id_conductor`, `fecha_registro`, `tipo_vehiculo`, `modelo_vehiculo`, `zona_habitual` |
| `conexiones_conductores.xlsx` | 11240 de datos | 4: `semana`, `id_conductor`, `horas_conectado`, `horas_en_viaje` |
| `solicitudes_viaje.xlsx` | 80400 de datos. La hoja tiene 80405 filas: título, línea de generación, dos filas vacías, encabezado en la fila 5 y los datos. | 13: `id_viaje`, `fecha_hora_solicitud`, `zona_origen`, `zona_destino`, `km_estimados`, `tarifa_sugerida`, `tarifa_propuesta`, `ofertas_recibidas`, `tarifa_acordada`, `id_conductor`, `minutos_espera`, `estado`, `calificacion` |
| `Ficha_cliente3.pdf` | 1 página | No es tabla de datos. Se leyó el texto. |

`zonas.csv` usa punto y coma y UTF-8 con BOM.

## Errores encontrados

No se limpió nada. El detalle está en `informe_analisis_datos.md`.

- Conductores: 3 filas idénticas de más (CD0056, CD0118, CD0215). Quedan 300 identificadores, como dice la ficha. 2 fechas nulas, 1 modelo nulo, variantes de `tipo_vehiculo` y modelos `2.022,0`, `-2024`, `-2010` y `-`.
- Conexiones: 55 filas idénticas de más; 58 filas sobran en la pareja semana + conductor; 115 filas están en claves repetidas. 27 semanas nulas y 3 con el texto `SUBTOTAL`. 3 conductores nulos. `horas_conectado`: 28 nulas, 28 no numéricas, 27 negativas y 3 mayores de 168 horas. Las 27 negativas son las mismas en que `horas_en_viaje` las supera. Semanas fuera del periodo: 2025-03-11 (1), 2026-11-05 (1), 2026-12-01 (3) y 2026-12-10 (2).
- Solicitudes: 400 `id_viaje` repetidos en filas idénticas. 202 fechas nulas, 23 anteriores a noviembre de 2025 y 16 desde noviembre de 2026. 200 `zona_origen` fuera del catálogo: `z05` (69), `Z00` (70) y `Z13` (61). `tarifa_propuesta` con 123 nulos, 277 textos y 199 negativos. 19 grafías de `estado`.
- Los nulos de conductor, espera, tarifa acordada y calificación siguen el estado del viaje (sin conductor o cancelado). Se documentan como patrón del archivo, no como celdas corregidas.

## Decisiones de diseño

- Siete tablas: `zona`, `conductor`, `solicitud`, `conexion_semanal`, `usuario`, `carga_archivo` y `detalle_rechazo`.
- `id_viaje` e `id_conductor` siguen siendo las llaves de negocio. Los duplicados se rechazan en la carga del Momento 2; no se quitan ahora.
- La solicitud puede no tener conductor. La llave foránea admite nulo.
- No hay llave foránea entre `solicitud` y `conexion_semanal`. Se cruzan por conductor y por la semana de la fecha.
- El filtro de municipio usa `zona.municipio`. El aprovechamiento por zona usa `conductor.cod_zona_habitual`, porque el archivo semanal no trae zona.
- `usuario` no sale de los Excel. La pide el inicio de sesión del curso, con perfiles administrador y consulta.
- Cada fila de negocio guarda `id_carga` para saber de qué archivo salió.

## Indicadores y fuentes

| Indicador | Meta | Columnas |
| --- | --- | --- |
| Porcentaje de viajes completados | ≥ 85 % (cliente). Amarillo y rojo: propuesta del grupo. | `estado` |
| Tiempo promedio de espera | ≤ 8 minutos (cliente). Amarillo y rojo: propuesta del grupo. | `minutos_espera` |
| Porcentaje de cancelaciones | < 10 % de los viajes con conductor (cliente). Amarillo y rojo: propuesta del grupo. | `estado`, `id_conductor` |
| Aprovechamiento de conductores | ≥ 50 % (cliente). Amarillo y rojo: propuesta del grupo. | `horas_en_viaje`, `horas_conectado`; zona habitual si se filtra |
| Porcentaje de solicitudes sin conductor | ≤ 10 % (propuesta del grupo) | `estado`, `zona_origen`, hora de `fecha_hora_solicitud` |
| Desviación absoluta de la tarifa sugerida | ≤ 10 % (propuesta del grupo) | `tarifa_sugerida`, `tarifa_acordada` |

No se calcularon resultados. Las columnas usadas existen en los archivos.

## Integrantes

| Rol | Persona | GitHub |
| --- | --- | --- |
| Líder y analista de negocio | Carlos Alberto Galviz Seni | Carlosgalvizs |
| Ingeniero de datos | Jesús Viloria | jesusv76 |
| Desarrollador de la lógica | José Carlos Vargas | jkarvar |
| Desarrollador de pantallas | Armando Guerra | AGSolutionsco |
| Calidad y despliegue | Adela García Pautt | PENDIENTE |

Carlos queda como líder, como ya estaba confirmado. No se inventó el usuario de GitHub de Adela.

## Información pendiente

- Repositorio: https://github.com/AGSolutionsco/tablero-tarifa-libre-grupo5.git (ya existe).
- Invitaciones a los integrantes y a `jacrespoe`: pendientes de confirmar.
- Un commit propio de cada integrante: pendiente. No se simularon.
- Usuario GitHub de Adela García Pautt.
- Programa académico de Carlos Alberto Galviz Seni y de Adela García Pautt.
- Cómo decide hoy el gerente, sin tablero: no está en la ficha.
- Dirección del tablero: la entrega el docente en el Momento 2.
- Metas oficiales de «sin conductor» y de la desviación de tarifa, y los umbrales amarillo y rojo: hoy son propuesta del grupo.

## Entregables generados

- `documentos/Proyecto_BI_Grupo5_Momento1.docx`
- `documentos/Proyecto_BI_Grupo5_Momento1.pdf` (10 páginas, exportado con Microsoft Word)
- `docs/diagrama_base_de_datos.png`
- `docs/diagrama_base_de_datos.pdf`
- `docs/boceto_tablero.png`
- `analisis/informe_analisis_datos.md`
- `analisis/VERIFICACION_FINAL.md`
- `datos/README.md`
- `README.md`

El boceto dentro del Word está a un tamaño menor que el archivo de `docs/`, para que el PDF conserve las diez páginas. La imagen no está deformada. La versión nítida es `docs/boceto_tablero.png`.

## Comprobaciones

1. Los cinco integrantes están en el acta, con código y correo suministrados.
2. Carlos Alberto Galviz Seni aparece como líder y analista de negocio.
3. Los otros cuatro roles están repartidos.
4. Los seis indicadores tienen fórmula, unidad de sentido en el semáforo y columnas reales.
5. El diseño de las siete tablas coincide con el diagrama: mismas tablas, PK, FK y cardinalidades.
6. El diagrama y el boceto están insertados en la plantilla.
7. El README describe el Momento 1 y no afirma que el tablero esté publicado.
8. Se revisaron las diez páginas del PDF. El encabezado institucional, el pie «Grupo N.º 5» y las tablas se leen. No hay página en blanco.
9. Solo está marcada la evidencia que ya está en el documento. El repositorio y los commits no se marcaron.
10. En el seguimiento no hay porcentajes inventados ni commits atribuidos a una persona.

## Problemas que no se resolvieron

- El repositorio ya existe, pero faltan confirmar invitaciones y los commits propios. Falta el usuario de GitHub de Adela.
- No se puede afirmar un commit por integrante sin que cada quien lo haga.
- El ejemplo diligenciado del Momento 1 de Arepa Dorada no estaba disponible. El ejemplo hallado es del Momento 2 y se usó solo como referencia de detalle.
- La ficha no dice cómo decide hoy el gerente.
- En el PDF, el boceto queda más pequeño que el PNG de `docs/` para no pasar de diez páginas.
- En el diagrama, las marcas de origen y destino quedan cerca del borde superior de `solicitud`. Se leen, pero el espacio es justo.
