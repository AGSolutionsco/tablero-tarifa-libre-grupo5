# Datos del cliente

Cliente: Tarifa Libre.  
Sector: movilidad.  
Periodo declarado en la ficha: noviembre de 2025 a octubre de 2026.

Los archivos originales **no están en esta carpeta**. La ficha advierte que salen tal cual del sistema y que hay que revisarlos antes de cargarlos. No se modificaron, no se limpiaron y no se publican aquí hasta que el docente confirme si pueden subirse al repositorio.

## Archivos que entregó el cliente

| Archivo | Qué es | Separador / lectura |
| --- | --- | --- |
| `zonas.csv` | Catálogo de zonas | Punto y coma. Codificación UTF-8 con BOM. Encabezado en la primera fila. |
| `conductores.xlsx` | Conductores registrados | Hoja `Hoja1`. Encabezado en la primera fila. |
| `solicitudes_viaje.xlsx` | Cada solicitud, con o sin conductor | Hoja `Hoja1`. El encabezado real está en la fila 5. Antes hay un título, la línea «Generado por el sistema el 03/11/2026 07:42» y dos filas vacías. |
| `conexiones_conductores.xlsx` | Horas conectado y en viaje por conductor y semana | Hoja `Hoja1`. Encabezado en la primera fila. |

El detalle de filas, columnas y errores visibles está en `analisis/informe_analisis_datos.md`. Esa inspección solo leyó los archivos.

## Cómo usarlos en el Momento 2

1. Conservar una copia intacta de los cuatro archivos.
2. Leer `solicitudes_viaje.xlsx` tomando la fila 5 como encabezado.
3. Leer `zonas.csv` con separador `;` y UTF-8 con BOM.
4. Rechazar en la carga lo que no cumpla las reglas. No corregir celdas a mano en el Excel ni en PostgreSQL.
5. Registrar en `carga_archivo` y `detalle_rechazo` lo leído, lo cargado y el motivo de cada rechazo.
