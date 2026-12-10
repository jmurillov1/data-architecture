-- Almacén analítico (OLAP): una copia por forma de cargar, para compararlas.
CREATE SCHEMA cc;        -- copia completa
CREATE SCHEMA inc;       -- incremental por marca
CREATE SCHEMA cdc;       -- captura de cambios
CREATE SCHEMA tablero;   -- lo que mira la gerencia
CREATE SCHEMA control;   -- marcas y registro de cada carga

CREATE TABLE cc.clientes (
  id_cliente INT PRIMARY KEY, nombre TEXT, apellido TEXT, email TEXT, telefono TEXT,
  ciudad TEXT, pais TEXT, fecha_modif TIMESTAMPTZ
);
CREATE TABLE cc.facturas (
  id_factura INT PRIMARY KEY, id_cliente INT, fecha DATE, total NUMERIC(10,2), fecha_modif TIMESTAMPTZ
);

-- Estación 3: sin clave primaria, a propósito
CREATE TABLE inc.facturas_sin_clave (
  id_factura INT, id_cliente INT, fecha DATE, total NUMERIC(10,2), fecha_modif TIMESTAMPTZ
);
-- Estación 4: con clave primaria, para cargar por clave (ON CONFLICT)
CREATE TABLE inc.facturas (
  id_factura INT PRIMARY KEY, id_cliente INT, fecha DATE, total NUMERIC(10,2), fecha_modif TIMESTAMPTZ
);

CREATE TABLE cdc.facturas (
  id_factura INT PRIMARY KEY, id_cliente INT, fecha DATE, total NUMERIC(10,2), fecha_modif TIMESTAMPTZ
);

CREATE TABLE tablero.ventas_dia (
  fecha DATE PRIMARY KEY, facturas INT NOT NULL, total NUMERIC(10,2) NOT NULL
);

CREATE TABLE control.marcas (
  copia TEXT PRIMARY KEY,
  valor TEXT NOT NULL
);
CREATE TABLE control.cargas (
  id      SERIAL PRIMARY KEY,
  copia   TEXT NOT NULL,
  run_id  TEXT NOT NULL,
  leidas  INT NOT NULL,
  detalle TEXT,
  momento TIMESTAMPTZ NOT NULL DEFAULT now()
);
