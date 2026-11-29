-- Paso 6 de la guía: en cada archivo, leídas = cargadas + rechazadas,
-- y lo contado coincide con lo que realmente quedó en las tablas.
SELECT a.nombre_archivo,
       a.fecha_carga,
       a.filas_leidas,
       a.filas_cargadas,
       a.filas_rechazadas,
       a.filas_leidas = a.filas_cargadas + a.filas_rechazadas           AS cuadra,
       (SELECT COUNT(*) FROM fila_rechazada r WHERE r.id_carga = a.id_carga) AS rechazos_guardados,
       CASE a.tipo_archivo
         WHEN 'zonas'       THEN (SELECT COUNT(*) FROM zona             z WHERE z.id_carga = a.id_carga)
         WHEN 'conductores' THEN (SELECT COUNT(*) FROM conductor        c WHERE c.id_carga = a.id_carga)
         WHEN 'conexiones'  THEN (SELECT COUNT(*) FROM conexion_semanal x WHERE x.id_carga = a.id_carga)
         WHEN 'solicitudes' THEN (SELECT COUNT(*) FROM solicitud        s WHERE s.id_carga = a.id_carga)
       END AS filas_en_tabla
FROM archivo_carga a
ORDER BY a.id_carga;

-- Motivos de rechazo por archivo (para la tabla «Registro de carga» del documento)
SELECT a.nombre_archivo, r.motivo, COUNT(*) AS filas
FROM fila_rechazada r JOIN archivo_carga a USING (id_carga)
GROUP BY a.nombre_archivo, r.motivo
ORDER BY a.nombre_archivo, filas DESC;

-- Correcciones que hizo el programa (para la tabla de problemas de calidad)
SELECT a.nombre_archivo, j.columna, j.regla, COUNT(*) AS filas
FROM fila_ajustada j JOIN archivo_carga a USING (id_carga)
GROUP BY a.nombre_archivo, j.columna, j.regla
ORDER BY a.nombre_archivo, filas DESC;
