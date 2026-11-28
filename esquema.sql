-- Tarifa Libre · Grupo 5 · Momento 1
-- Diseño convertido a PostgreSQL. La creación en el servidor del curso es del Momento 2.
-- Universidad Autónoma del Caribe · Inteligencia de Negocios

CREATE TABLE usuario (
    id_usuario   SERIAL PRIMARY KEY,
    nombre       VARCHAR(120) NOT NULL,
    correo       VARCHAR(120) NOT NULL UNIQUE,
    clave_hash   VARCHAR(255) NOT NULL,
    perfil       VARCHAR(20)  NOT NULL CHECK (perfil IN ('administrador', 'consulta')),
    activo       BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE carga_archivo (
    id_carga          SERIAL PRIMARY KEY,
    nombre_archivo    VARCHAR(180) NOT NULL,
    tipo_archivo      VARCHAR(40)  NOT NULL,
    fecha_carga       TIMESTAMP    NOT NULL DEFAULT NOW(),
    id_usuario        INTEGER      NOT NULL REFERENCES usuario(id_usuario),
    filas_leidas      INTEGER      NOT NULL CHECK (filas_leidas >= 0),
    filas_cargadas    INTEGER      NOT NULL CHECK (filas_cargadas >= 0),
    filas_rechazadas  INTEGER      NOT NULL CHECK (filas_rechazadas >= 0),
    CHECK (filas_leidas = filas_cargadas + filas_rechazadas)
);

CREATE TABLE detalle_rechazo (
    id_rechazo      SERIAL PRIMARY KEY,
    id_carga        INTEGER      NOT NULL REFERENCES carga_archivo(id_carga),
    numero_fila     INTEGER      NOT NULL CHECK (numero_fila > 0),
    columna         VARCHAR(60),
    valor_original  TEXT,
    motivo          VARCHAR(255) NOT NULL
);

CREATE TABLE zona (
    cod_zona   VARCHAR(4)  PRIMARY KEY,
    nombre     VARCHAR(60) NOT NULL,
    municipio  VARCHAR(40) NOT NULL,
    id_carga   INTEGER     NOT NULL REFERENCES carga_archivo(id_carga)
);

CREATE TABLE conductor (
    id_conductor       VARCHAR(10) PRIMARY KEY,
    fecha_registro     DATE,
    tipo_vehiculo      VARCHAR(20) NOT NULL,
    modelo_vehiculo    VARCHAR(20),
    cod_zona_habitual  VARCHAR(4)  NOT NULL REFERENCES zona(cod_zona),
    id_carga           INTEGER     NOT NULL REFERENCES carga_archivo(id_carga)
);

CREATE TABLE solicitud (
    id_viaje              VARCHAR(12) PRIMARY KEY,
    fecha_hora_solicitud  TIMESTAMP,
    cod_zona_origen       VARCHAR(4) NOT NULL REFERENCES zona(cod_zona),
    cod_zona_destino      VARCHAR(4) NOT NULL REFERENCES zona(cod_zona),
    km_estimados          NUMERIC(4,1) CHECK (km_estimados IS NULL OR km_estimados >= 0),
    tarifa_sugerida       INTEGER CHECK (tarifa_sugerida IS NULL OR tarifa_sugerida >= 0),
    tarifa_propuesta      NUMERIC(12,2),
    ofertas_recibidas     SMALLINT CHECK (ofertas_recibidas IS NULL OR ofertas_recibidas >= 0),
    tarifa_acordada       NUMERIC(12,2),
    id_conductor          VARCHAR(10) REFERENCES conductor(id_conductor),
    minutos_espera        NUMERIC(5,1) CHECK (minutos_espera IS NULL OR minutos_espera >= 0),
    estado                VARCHAR(40) NOT NULL,
    calificacion          SMALLINT CHECK (calificacion IS NULL OR (calificacion BETWEEN 1 AND 5)),
    id_carga              INTEGER NOT NULL REFERENCES carga_archivo(id_carga)
);

CREATE TABLE conexion_semanal (
    semana            DATE        NOT NULL,
    id_conductor      VARCHAR(10) NOT NULL REFERENCES conductor(id_conductor),
    horas_conectado   NUMERIC(6,1) CHECK (horas_conectado IS NULL OR (horas_conectado > 0 AND horas_conectado <= 168)),
    horas_en_viaje    NUMERIC(6,1) CHECK (horas_en_viaje IS NULL OR horas_en_viaje >= 0),
    id_carga          INTEGER NOT NULL REFERENCES carga_archivo(id_carga),
    PRIMARY KEY (semana, id_conductor),
    CHECK (horas_en_viaje IS NULL OR horas_conectado IS NULL OR horas_en_viaje <= horas_conectado)
);

CREATE INDEX idx_solicitud_fecha ON solicitud (fecha_hora_solicitud);
CREATE INDEX idx_solicitud_origen ON solicitud (cod_zona_origen);
CREATE INDEX idx_solicitud_destino ON solicitud (cod_zona_destino);
CREATE INDEX idx_solicitud_estado ON solicitud (estado);
CREATE INDEX idx_solicitud_conductor ON solicitud (id_conductor);
CREATE INDEX idx_conexion_semana ON conexion_semanal (semana);
CREATE INDEX idx_zona_municipio ON zona (municipio);
