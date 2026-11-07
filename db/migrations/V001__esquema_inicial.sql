-- V001 · Esquema inicial de la API de evaluaciones
-- Escala de notas: 0.0 a 5.0 (una cifra decimal).
-- Regla de oro de las migraciones: una vez aplicada en algún ambiente, este archivo
-- NO se edita. Cualquier cambio nuevo va en un archivo nuevo (V002__..., V003__...).

CREATE TABLE usuarios (
    id             BIGSERIAL     PRIMARY KEY,
    email          VARCHAR(254)  NOT NULL UNIQUE,
    nombre         VARCHAR(120)  NOT NULL,
    rol            VARCHAR(12)   NOT NULL CHECK (rol IN ('admin', 'docente', 'estudiante')),
    password_hash  VARCHAR(100)  NOT NULL,
    creado_en      TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE cursos (
    id          BIGSERIAL     PRIMARY KEY,
    codigo      VARCHAR(20)   NOT NULL UNIQUE,
    nombre      VARCHAR(160)  NOT NULL,
    docente_id  BIGINT        NOT NULL REFERENCES usuarios (id),
    creado_en   TIMESTAMPTZ   NOT NULL DEFAULT now()
);

-- Qué estudiantes están inscritos en qué curso.
CREATE TABLE inscripciones (
    curso_id       BIGINT  NOT NULL REFERENCES cursos (id)   ON DELETE CASCADE,
    estudiante_id  BIGINT  NOT NULL REFERENCES usuarios (id) ON DELETE CASCADE,
    PRIMARY KEY (curso_id, estudiante_id)
);

-- Una actividad evaluable de un curso (parcial, taller, proyecto...) con su peso en %.
CREATE TABLE actividades (
    id        BIGSERIAL     PRIMARY KEY,
    curso_id  BIGINT        NOT NULL REFERENCES cursos (id) ON DELETE CASCADE,
    nombre    VARCHAR(160)  NOT NULL,
    peso      NUMERIC(5,2)  NOT NULL CHECK (peso > 0 AND peso <= 100),
    UNIQUE (curso_id, nombre)
);

-- La nota que un estudiante sacó en una actividad. Solo puede haber una por pareja.
CREATE TABLE notas (
    id             BIGSERIAL    PRIMARY KEY,
    actividad_id   BIGINT       NOT NULL REFERENCES actividades (id) ON DELETE CASCADE,
    estudiante_id  BIGINT       NOT NULL REFERENCES usuarios (id)    ON DELETE CASCADE,
    valor          NUMERIC(3,1) NOT NULL CHECK (valor >= 0 AND valor <= 5),
    creado_en      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    actualizado_en TIMESTAMPTZ  NOT NULL DEFAULT now(),
    UNIQUE (actividad_id, estudiante_id)
);

-- Índices para que las consultas del día de boletines sigan rápidas (HU-04):
-- "dame las notas de este estudiante" y "dame las actividades de este curso".
CREATE INDEX idx_notas_estudiante    ON notas (estudiante_id);
CREATE INDEX idx_actividades_curso   ON actividades (curso_id);
CREATE INDEX idx_cursos_docente      ON cursos (docente_id);
CREATE INDEX idx_inscripciones_estud ON inscripciones (estudiante_id);
