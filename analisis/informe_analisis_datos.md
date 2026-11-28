# Informe de inspección — Tarifa Libre, Grupo 5

Momento 1. Inteligencia de Negocios, Universidad Autónoma del Caribe.

Esta inspección solo lee los archivos. No los modifica, no borra filas y no corrige valores. La limpieza programada corresponde al Momento 2.

El ejemplo resuelto del Momento 1 de Alimentos Arepa Dorada no venía en los archivos de esta entrega. Sí se revisó después el `Ejemplo_resuelto_Momento2` (Arepa Dorada): se usó solo para calibrar el nivel de detalle del diseño hacia PostgreSQL. No se copió su cliente, sus tablas ni sus cifras. El formato del Momento 1 se tomó de la guía oficial y de la ficha de Tarifa Libre.

Herramientas: Python, pandas, openpyxl y el módulo `csv` de la biblioteca estándar (el CSV se leyó con pandas usando separador `;`).

## Ficha del cliente

Fuente: `Ficha_cliente3.pdf`, grupos 5 y 6, sector movilidad. Empresa ficticia. Datos declarados de noviembre de 2025 a octubre de 2026.

| Dato | Qué dice la ficha |
| --- | --- |
| Actividad | Aplicación de viajes en carro y moto en Barranquilla, Soledad, Malambo y Puerto Colombia. El pasajero propone la tarifa y los conductores aceptan o hacen una contraoferta. La ficha habla de 300 conductores registrados. |
| Cómo opera | El pasajero pide un viaje entre zonas. La aplicación muestra una tarifa sugerida según la distancia y el pasajero propone la suya. Si nadie ofrece, el viaje queda sin conductor. Con oferta aceptada, el pasajero espera, viaja y califica. Pasajero o conductor pueden cancelar. Cada semana se registran horas conectadas y horas en viaje. |
| Quién decide | El gerente de operaciones de la ciudad. |
| Decisión | Cada semana decide en qué zonas y horarios dar incentivos a los conductores y si ajustar la tarifa sugerida. |
| Frecuencia | Semanal, con revisión diaria de los fines de semana. |
| Cómo decide hoy, sin tablero | No aparece en la ficha. Queda pendiente. No se inventa un método. |
| Metas que el cliente ya tiene | Al menos 85 % de las solicitudes terminan en viaje completado. Espera promedio de 8 minutos o menos. Cancelaciones, de pasajero y de conductor, por debajo del 10 % de los viajes con conductor. Conductores en viaje al menos el 50 % de las horas conectadas. |

## zonas.csv

| Dato | Valor |
| --- | --- |
| Filas de datos | 12 |
| Columnas | 3: `cod_zona`, `zona`, `municipio` |
| Tipos aparentes | Texto, texto, texto |
| Nulos | 0 |
| Filas duplicadas | 0 |
| `cod_zona` repetido | 0 |

Lectura: separador `;`, UTF-8 con BOM, encabezado en la primera fila. No hay fila introductoria.

Contenido: Z01 Centro, Z02 El Prado, Z03 Riomar, Z04 Alto Prado, Z05 Villa Country, Z06 Suroccidente, Z07 Metropolitana y Z08 Rebolo, en Barranquilla. Z09 Soledad y Z12 Aeropuerto, en Soledad. Z10 Malambo, en Malambo. Z11 Puerto Colombia, en Puerto Colombia.

No se vieron errores de contenido. El BOM y el punto y coma son el formato anunciado por el cliente, no un error.

## conductores.xlsx

| Dato | Valor |
| --- | --- |
| Hoja | `Hoja1` |
| Filas de datos | 303 |
| Columnas | 5: `id_conductor`, `fecha_registro`, `tipo_vehiculo`, `modelo_vehiculo`, `zona_habitual` |
| Identificadores distintos | 300 |

Tipos aparentes: `id_conductor` texto (`CD` y dígitos); `fecha_registro` fecha; `tipo_vehiculo` texto; `modelo_vehiculo` texto que debería ser un año; `zona_habitual` código de zona.

Nulos: `fecha_registro` 2, `modelo_vehiculo` 1, el resto 0.

Errores e inconsistencias visibles:

- 3 filas duplicadas exactas: CD0056, CD0118 y CD0215. Cada una aparece dos veces con los mismos valores. Por eso hay 303 filas y 300 identificadores, cifra que sí coincide con la ficha.
- `tipo_vehiculo` no está escrito de una sola forma: Carro 196, Moto 104, « Carro» 1, «CARRO» 1, «moto » 1.
- `modelo_vehiculo`: además del nulo, aparecen `2.022,0` (2 filas), `-2024` (1), `-2010` (1) y `-` (1). El resto son años de 2010 a 2025.
- `zona_habitual` usa códigos que sí existen en `zonas.csv`. No hay nombres de zona en esta columna. Z10, Z11 y Z12 no aparecen como zona habitual: es una observación, no una fila rota.
- Las fechas de registro que sí tienen valor van del 2023-12-02 al 2025-10-30. Son anteriores al periodo operativo de los viajes. No se marcan como fecha inválida: un conductor puede registrarse antes. Las dos fechas nulas sí quedan como dato faltante.

## conexiones_conductores.xlsx

| Dato | Valor |
| --- | --- |
| Hoja | `Hoja1` |
| Filas | 11240 |
| Columnas | 4: `semana`, `id_conductor`, `horas_conectado`, `horas_en_viaje` |

Tipos aparentes: `semana` fecha, con algunas celdas de texto; `id_conductor` texto; `horas_conectado` numérico mezclado con texto; `horas_en_viaje` numérico.

Nulos: `semana` 27, `id_conductor` 3, `horas_conectado` 28, `horas_en_viaje` 3.

Errores e inconsistencias visibles:

- 55 filas duplicadas exactas.
- 58 filas sobran si la clave es `semana` + `id_conductor`. Hay 115 filas dentro de claves repetidas, así que no todas las repeticiones son copias idénticas.
- 3 filas traen el texto `SUBTOTAL` en `semana`. No es una fecha.
- Los `id_conductor` que sí tienen valor existen en `conductores.xlsx`. Los 3 nulos no se pueden relacionar.
- `horas_conectado` tiene 28 valores no numéricos: 9 celdas con `-` y 19 con coma decimal (por ejemplo `26,1`, `9,1`, `21,0`).
- 27 valores de `horas_conectado` son negativos (ejemplos: -17,3; -22,4; -12,5).
- 3 valores superan las 168 horas de una semana: 81557, 31198 y 49844.
- En esas mismas 27 filas de horas negativas, `horas_en_viaje` es mayor que `horas_conectado`. No hay otros casos.
- `horas_en_viaje`, donde es numérica, va de 0,2 a 50,6. No hay negativos.
- Semanas fuera del periodo declarado: 2025-03-11 (1 fila), 2026-11-05 (1), 2026-12-01 (3) y 2026-12-10 (2).
- Hay 200 filas con semana 2025-10-27. Esa fecha es anterior al 1 de noviembre de 2025, pero esa semana calendario incluye el inicio del periodo. Se deja como observación de frontera, no como fecha inválida.

## solicitudes_viaje.xlsx

| Dato | Valor |
| --- | --- |
| Hoja | `Hoja1` |
| Filas físicas de la hoja | 80405 |
| Filas antes del encabezado | 4: título «TARIFA LIBRE - SOLICITUDES DE VIAJE», línea «Generado por el sistema el 03/11/2026 07:42» y dos filas vacías |
| Fila del encabezado | 5 |
| Filas de datos | 80400 |
| Columnas | 13 |

Columnas, en este orden: `id_viaje`, `fecha_hora_solicitud`, `zona_origen`, `zona_destino`, `km_estimados`, `tarifa_sugerida`, `tarifa_propuesta`, `ofertas_recibidas`, `tarifa_acordada`, `id_conductor`, `minutos_espera`, `estado`, `calificacion`.

Tipos aparentes:

| Columna | Tipo aparente |
| --- | --- |
| `id_viaje` | Texto `V` + dígitos. 0 nulos. 0 fuera del patrón. |
| `fecha_hora_solicitud` | Fecha y hora. 202 nulos. Las demás se leen como fecha. |
| `zona_origen`, `zona_destino` | Código de zona. |
| `km_estimados` | Número. Mínimo 1,5; máximo 12,8. Sin nulos ni negativos. |
| `tarifa_sugerida` | Entero. Mínimo 5800; máximo 22700. Sin nulos ni negativos. |
| `tarifa_propuesta` | Número mezclado con texto. |
| `ofertas_recibidas` | Entero de 0 a 5. Sin nulos. |
| `tarifa_acordada` | Número. 30502 nulos. Donde existe, va de 5300 a 26000. |
| `id_conductor` | Texto. 21633 nulos. |
| `minutos_espera` | Número. 21633 nulos. Donde existe, va de 0 a 62,6. Hay 7 ceros. |
| `estado` | Texto, con varias grafías. 0 nulos. |
| `calificacion` | Entero de 1 a 5. 30502 nulos. Ninguna fuera de 1 a 5. |

Errores e inconsistencias visibles:

- 400 `id_viaje` repetidos. Las filas repetidas revisadas son copias idénticas. `duplicados de fila` = 400.
- 202 fechas de solicitud nulas.
- El mínimo leído es 2025-01-11 y el máximo 2026-12-10. Hay 23 fechas anteriores al 1 de noviembre de 2025 y 16 desde el 1 de noviembre de 2026. Quedan fuera del periodo declarado.
- `zona_origen` fuera del catálogo en 200 filas: `z05` 69, `Z00` 70 y `Z13` 61. `z05` es la misma zona Z05 escrita en minúscula. `Z00` y `Z13` no existen en `zonas.csv`.
- `zona_destino` no tiene nulos ni códigos fuera del catálogo.
- `tarifa_propuesta`: 123 nulas, 277 no numéricas y 199 negativas. Entre las no numéricas están valores con punto de miles y coma decimal (`13.900,0`, `10.000,0`) y el texto `-`. El mínimo numérico leído es -24100 y el máximo 26000.
- `estado` tiene 19 grafías. Las formas dominantes son Completado (49644), Sin conductor (21556), Cancelado por pasajero (5920) y Cancelado por conductor (2904). El resto cambia mayúsculas, espacios o tildes: « Completado», «COMPLETADO», «completado », «Completádo», «SIN CONDUCTOR», « Sin conductor», «sin conductor », «Cáncelado por pasajero», «cancelado por pasajero », «CANCELADO POR PASAJERO», « Cancelado por conductor», « Cancelado por pasajero», «Cáncelado por conductor», «CANCELADO POR CONDUCTOR» y «cancelado por conductor ».

Patrón coherente con la ficha, que no se trata como error de captura:

- Las 21633 filas sin `id_conductor` son exactamente las de la familia «sin conductor». En esas filas `ofertas_recibidas` es 0, y `minutos_espera`, `tarifa_acordada` y `calificacion` están vacíos.
- No hay solicitudes con ofertas en cero y conductor asignado, ni ofertas positivas sin conductor.
- No hay `tarifa_acordada` cuando falta el conductor.
- Las 8869 filas con conductor y sin `tarifa_acordada` son las cancelaciones, en todas sus grafías. Tampoco tienen calificación.
- Los 30502 nulos de `calificacion` y de `tarifa_acordada` son sin conductor más cancelados.
- Todo `id_conductor` presente existe en `conductores.xlsx`.

## Relaciones que los archivos sí permiten

- `conductores.zona_habitual` → `zonas.cod_zona`. En los datos actuales, los códigos habituales existen.
- `solicitudes.zona_origen` y `solicitudes.zona_destino` → `zonas.cod_zona`. El destino cuadra. El origen tiene 200 códigos que no cuadran.
- `solicitudes.id_conductor` → `conductores.id_conductor`, cuando el viaje tiene conductor.
- `conexiones.id_conductor` → `conductores.id_conductor`, cuando el identificador no es nulo.
- No hay una columna común entre `solicitudes_viaje` y `conexiones_conductores` distinta de `id_conductor`. La semana de una solicitud se puede calcular desde `fecha_hora_solicitud`, pero esa semana no viene escrita en el archivo de solicitudes. No se inventa una llave foránea directa entre esas dos tablas.

## Indicadores que sí se pueden calcular

Los seis indicadores del documento usan solo columnas que existen. Las metas de completados, espera, cancelaciones y aprovechamiento son las de la ficha. Los umbrales amarillo y rojo de esos cuatro, y la meta completa de los otros dos, son propuesta del grupo. No se calcularon resultados: este momento no limpia ni resume cifras de negocio.

La normalización del estado (espacios, mayúsculas y tildes) es una regla del Momento 2. Las fórmulas la nombran para que el cálculo futuro no deje por fuera las grafías minoritarias. No se aplicó sobre los archivos.

| Indicador | Para qué sirve | Fórmula | Unidad | Meta | Verde | Amarillo | Rojo | Columnas |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Porcentaje de viajes completados | Ver si se cumple la meta de viajes que sí terminan. | `(N con estado canónico Completado / N solicitudes) × 100` | % | ≥ 85 % (cliente) | ≥ 85 % | ≥ 75 % y < 85 % (propuesta) | < 75 % (propuesta) | `estado` |
| Tiempo promedio de espera | Ver si la espera se pasa de los 8 minutos. Un valor menor es mejor. | `promedio(minutos_espera)` donde el valor no es nulo. Esos nulos coinciden con «sin conductor» y no se rellenan con cero. | minutos | ≤ 8 (cliente) | ≤ 8 | > 8 y ≤ 12 (propuesta) | > 12 (propuesta) | `minutos_espera` |
| Porcentaje de cancelaciones | Ver las cancelaciones sobre los viajes que sí tuvieron conductor, como pide la ficha. Un valor menor es mejor. | `(N con estado canónico Cancelado por pasajero o Cancelado por conductor / N con id_conductor no nulo) × 100` | % | < 10 % (cliente) | < 10 % | ≥ 10 % y < 15 % (propuesta) | ≥ 15 % (propuesta) | `estado`, `id_conductor` |
| Aprovechamiento de conductores | Ver qué parte del tiempo conectado se usa en viaje. Un valor mayor es mejor. | `(suma horas_en_viaje / suma horas_conectado) × 100`, solo filas con ambas horas numéricas y horas conectadas mayores que cero. | % | ≥ 50 % (cliente) | ≥ 50 % | ≥ 40 % y < 50 % (propuesta) | < 40 % (propuesta) | `horas_en_viaje`, `horas_conectado`. Si se filtra por zona, la zona sale de `conductores.zona_habitual`, porque la conexión no trae zona. |
| Porcentaje de solicitudes sin conductor | Señalar zonas y horarios donde falta oferta. Un valor menor es mejor. | `(N con estado canónico Sin conductor / N solicitudes) × 100` | % | ≤ 10 % (propuesta del grupo) | ≤ 10 % | > 10 % y ≤ 18 % (propuesta) | > 18 % (propuesta) | `estado`. El corte por zona usa `zona_origen`. El corte por horario usa la hora de `fecha_hora_solicitud`. |
| Desviación absoluta de la tarifa sugerida | Ver si la tarifa que la aplicación sugiere queda lejos de la que se acuerda. Un valor menor es mejor. Responde la segunda parte de la pregunta del gerente. | `promedio( abs(tarifa_acordada - tarifa_sugerida) / tarifa_sugerida × 100 )` donde hay tarifa acordada y la sugerida es mayor que cero. | % | ≤ 10 % (propuesta del grupo) | ≤ 10 % | > 10 % y ≤ 20 % (propuesta) | > 20 % (propuesta) | `tarifa_sugerida`, `tarifa_acordada` |

La meta del 10 % en solicitudes sin conductor es una banda inicial del grupo: la ficha ya exige 85 % de completados, y las solicitudes sin conductor compiten con las cancelaciones por el 15 % restante. El 18 % de rojo deja una zona de alerta antes de considerar el hueco grave. Se puede cambiar cuando el gerente la confirme.

La desviación usa la tarifa sugerida y no la propuesta del pasajero, porque la palanca del gerente es la sugerida. `tarifa_propuesta` existe y podrá verse en el detalle, pero no entra en este indicador.

Los umbrales de 75 %, 12 minutos, 15 %, 40 % y 20 % no están en la ficha. Son la primera banda de alerta, a una distancia corta de la meta, para que el semáforo no salte de verde a rojo sin una zona intermedia.
