-- Tarifa Libre · Grupo 5 · Momento 2
-- Universidad Autónoma del Caribe · Inteligencia de Negocios
-- Diseño del Momento 1 convertido a PostgreSQL 16.
-- Cambios frente al Momento 1:
--   * carga_archivo  -> archivo_carga      (nombre pedido en la guía del Momento 2)
--   * detalle_rechazo -> fila_rechazada    (nombre pedido en la guía del Momento 2)
--   * tabla nueva fila_ajustada: cada valor que el programa corrigió con una regla
--   * archivo_carga.id_usuario admite NULL
--   * conductor.modelo_vehiculo pasa de VARCHAR a SMALLINT (es un año)
--   * horas_conectado y horas_en_viaje, fecha y estado son NOT NULL: lo que no
--     tiene valor se rechaza en la carga, no se rellena.
-- La base de datos es la segunda barrera: aunque el programa de carga fallara,
-- PostgreSQL no aceptaría datos imposibles.

CREATE TABLE usuario (
    id_usuario   SERIAL PRIMARY KEY,
    nombre       VARCHAR(120) NOT NULL,
    correo       VARCHAR(120) NOT NULL UNIQUE,
    clave_hash   VARCHAR(255) NOT NULL,
    perfil       VARCHAR(20)  NOT NULL CHECK (perfil IN ('administrador', 'consulta')),
    activo       BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE archivo_carga (
    id_carga          SERIAL PRIMARY KEY,
    nombre_archivo    VARCHAR(180) NOT NULL,
    tipo_archivo      VARCHAR(40)  NOT NULL
                      CHECK (tipo_archivo IN ('zonas', 'conductores', 'conexiones', 'solicitudes')),
    fecha_carga       TIMESTAMP    NOT NULL DEFAULT NOW(),
    id_usuario        INTEGER      REFERENCES usuario(id_usuario),
    filas_leidas      INTEGER      NOT NULL CHECK (filas_leidas >= 0),
    filas_cargadas    INTEGER      NOT NULL CHECK (filas_cargadas >= 0),
    filas_rechazadas  INTEGER      NOT NULL CHECK (filas_rechazadas >= 0),
    CHECK (filas_leidas = filas_cargadas + filas_rechazadas)
);

CREATE TABLE fila_rechazada (
    id_rechazo      SERIAL PRIMARY KEY,
    id_carga        INTEGER      NOT NULL REFERENCES archivo_carga(id_carga) ON DELETE CASCADE,
    numero_fila     INTEGER      NOT NULL CHECK (numero_fila > 0),   -- fila del archivo original
    columna         VARCHAR(60),
    valor_original  TEXT,
    motivo          VARCHAR(255) NOT NULL
);

CREATE TABLE fila_ajustada (
    id_ajuste       SERIAL PRIMARY KEY,
    id_carga        INTEGER      NOT NULL REFERENCES archivo_carga(id_carga) ON DELETE CASCADE,
    numero_fila     INTEGER      NOT NULL CHECK (numero_fila > 0),
    columna         VARCHAR(60)  NOT NULL,
    valor_original  TEXT,
    valor_final     TEXT,
    regla           VARCHAR(255) NOT NULL
);

CREATE TABLE zona (
    cod_zona   VARCHAR(4)  PRIMARY KEY,
    nombre     VARCHAR(60) NOT NULL,
    municipio  VARCHAR(40) NOT NULL,
    id_carga   INTEGER     NOT NULL REFERENCES archivo_carga(id_carga)
);

CREATE TABLE conductor (
    id_conductor       VARCHAR(10) PRIMARY KEY,
    fecha_registro     DATE,
    tipo_vehiculo      VARCHAR(20) NOT NULL CHECK (tipo_vehiculo IN ('Carro', 'Moto')),
    modelo_vehiculo    SMALLINT CHECK (modelo_vehiculo IS NULL OR modelo_vehiculo BETWEEN 1980 AND 2027),
    cod_zona_habitual  VARCHAR(4)  NOT NULL REFERENCES zona(cod_zona),
    id_carga           INTEGER     NOT NULL REFERENCES archivo_carga(id_carga)
);

CREATE TABLE solicitud (
    id_viaje              VARCHAR(20) PRIMARY KEY,
    fecha_hora_solicitud  TIMESTAMP NOT NULL
                          CHECK (fecha_hora_solicitud >= '2025-11-01' AND fecha_hora_solicitud < '2026-12-01'),
    cod_zona_origen       VARCHAR(4) NOT NULL REFERENCES zona(cod_zona),
    cod_zona_destino      VARCHAR(4) NOT NULL REFERENCES zona(cod_zona),
    km_estimados          NUMERIC(4,1) NOT NULL CHECK (km_estimados >= 0),
    tarifa_sugerida       INTEGER NOT NULL CHECK (tarifa_sugerida >= 0),
    tarifa_propuesta      NUMERIC(12,2) NOT NULL CHECK (tarifa_propuesta >= 0),
    ofertas_recibidas     SMALLINT NOT NULL CHECK (ofertas_recibidas >= 0),
    tarifa_acordada       NUMERIC(12,2) CHECK (tarifa_acordada IS NULL OR tarifa_acordada >= 0),
    id_conductor          VARCHAR(10) REFERENCES conductor(id_conductor),
    minutos_espera        NUMERIC(5,1) CHECK (minutos_espera IS NULL OR minutos_espera >= 0),
    estado                VARCHAR(40) NOT NULL
                          CHECK (estado IN ('Completado', 'Sin conductor',
                                            'Cancelado por pasajero', 'Cancelado por conductor')),
    calificacion          SMALLINT CHECK (calificacion IS NULL OR calificacion BETWEEN 1 AND 5),
    id_carga              INTEGER NOT NULL REFERENCES archivo_carga(id_carga)
);

CREATE TABLE conexion_semanal (
    semana            DATE        NOT NULL
                      CHECK (semana >= '2025-10-27' AND semana <= '2026-10-31'),
    id_conductor      VARCHAR(10) NOT NULL REFERENCES conductor(id_conductor),
    horas_conectado   NUMERIC(6,1) NOT NULL CHECK (horas_conectado > 0 AND horas_conectado <= 168),
    horas_en_viaje    NUMERIC(6,1) NOT NULL CHECK (horas_en_viaje >= 0),
    id_carga          INTEGER NOT NULL REFERENCES archivo_carga(id_carga),
    PRIMARY KEY (semana, id_conductor),
    CHECK (horas_en_viaje <= horas_conectado)
);

CREATE INDEX idx_solicitud_fecha     ON solicitud (fecha_hora_solicitud);
CREATE INDEX idx_solicitud_origen    ON solicitud (cod_zona_origen);
CREATE INDEX idx_solicitud_destino   ON solicitud (cod_zona_destino);
CREATE INDEX idx_solicitud_estado    ON solicitud (estado);
CREATE INDEX idx_solicitud_conductor ON solicitud (id_conductor);
CREATE INDEX idx_conexion_semana     ON conexion_semanal (semana);
CREATE INDEX idx_zona_municipio      ON zona (municipio);
CREATE INDEX idx_rechazo_carga       ON fila_rechazada (id_carga);

