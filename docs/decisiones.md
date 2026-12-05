# Registro de decisiones — Tarifa Libre (Grupo 5)

Cliente 3 · movilidad · tablero de operaciones  
Universidad Autónoma del Caribe · Inteligencia de Negocios

| Decisión | Por qué | Opción descartada |
| --- | --- | --- |
| Corregir solo formatos inequívocos y rechazar el resto | Inventar un valor falsea los indicadores; un formato distinto del mismo dato no. | Rellenar vacíos con promedios. |
| Ante filas repetidas, conservar la primera | Contar dos veces el mismo viaje infla completados, tarifas y esperas. | Sumar o promediar las repetidas. |
| Catálogos fijos de estado, tipo y zonas | Unifican grafías (`completado`, `COMPLETADO`) y evitan zonas inventadas. | Guardar texto libre sin validar. |
| Indicadores calculados con SQL en PostgreSQL | Una sola fuente para el tablero y para las pruebas; responde rápido. | Recalcular leyendo los Excel en cada vista. |
| Contraseñas con bcrypt y variables en `.env` | El repositorio puede verlo cualquiera; la contraseña no debe ir en el código. | Guardar claves en texto plano o en el README. |
| Perfil consulta ve el tablero; administrador carga y gestiona usuarios | El gerente decide con el tablero, pero no debe alterar la carga. | Dar administrador a todos. |
| Publicar el tablero en internet en el Momento 4 | En el Momento 3 el enunciado dejó la publicación para este cierre; el docente debe entrar con su usuario. | Dejarlo solo en el computador del grupo. |
| Archivo de cierre de noviembre se carga por la pantalla, sin editar el Excel | Si hay que arreglar el archivo a mano, la carga no está terminada. | Limpiar noviembre en Excel antes de subir. |
| Ampliar `PERIODO_HASTA` hasta el 30/11/2026 | El cierre trae noviembre de 2026; con el tope en octubre todas las filas se rechazaban por periodo. | Corregir fechas en el Excel de cierre. |
| Calificar `id_viaje` con el año (`V0001-2026`) | El archivo de cierre reutiliza los mismos `id_viaje` de 2025 con fechas de 2026; sin el año casi todo noviembre caía como «ya está en la base». | Editar el Excel a mano o pisar los viajes de 2025. |

Última actualización: Momento 4.
