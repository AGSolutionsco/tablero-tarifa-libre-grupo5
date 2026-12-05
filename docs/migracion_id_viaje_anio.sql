-- Amplía id_viaje para guardar el calificado con año (V0001234-2026).
-- Vaciar solicitudes antes de recargar con la nueva regla.
ALTER TABLE solicitud ALTER COLUMN id_viaje TYPE VARCHAR(20);
