-- Amplía el periodo de solicitud hasta noviembre de 2026 (archivo de cierre Momento 4).
-- Ejecutar en bases ya creadas con el esquema anterior.

ALTER TABLE solicitud DROP CONSTRAINT IF EXISTS solicitud_fecha_hora_solicitud_check;
ALTER TABLE solicitud
  ADD CONSTRAINT solicitud_fecha_hora_solicitud_check
  CHECK (fecha_hora_solicitud >= '2025-11-01' AND fecha_hora_solicitud < '2026-12-01');
