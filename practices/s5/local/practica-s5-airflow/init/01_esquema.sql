-- Base de la tienda (OLTP). Se ejecuta solo la primera vez, con el volumen vacío.
SET TIME ZONE 'America/Guayaquil';

CREATE TABLE clientes (
  id_cliente  INT PRIMARY KEY,
  nombre      TEXT NOT NULL,
  apellido    TEXT NOT NULL,
  email       TEXT NOT NULL,
  telefono    TEXT,
  ciudad      TEXT,
  pais        TEXT,
  fecha_modif TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE facturas (
  id_factura  INT PRIMARY KEY,
  id_cliente  INT NOT NULL REFERENCES clientes (id_cliente),
  fecha       DATE NOT NULL,                       -- día de la venta
  total       NUMERIC(10,2) NOT NULL,
  fecha_modif TIMESTAMPTZ NOT NULL DEFAULT now()   -- la marca del incremental
);

-- Como en muchas aplicaciones: cada UPDATE mueve fecha_modif a la hora actual
CREATE FUNCTION fn_fecha_modif() RETURNS trigger AS $$
BEGIN
  NEW.fecha_modif := now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_clientes_fecha_modif BEFORE UPDATE ON clientes
  FOR EACH ROW EXECUTE FUNCTION fn_fecha_modif();
CREATE TRIGGER trg_facturas_fecha_modif BEFORE UPDATE ON facturas
  FOR EACH ROW EXECUTE FUNCTION fn_fecha_modif();

-- Índice para que el incremental no recorra toda la tabla
CREATE INDEX idx_facturas_fecha_modif ON facturas (fecha_modif);

-- Usuario con el que Airflow lee la tienda: solo lectura.
-- El permiso de replicación (para el CDC) se da a mano en la estación 5.
CREATE USER cargador WITH PASSWORD 'cargador';
GRANT CONNECT ON DATABASE tienda TO cargador;
GRANT USAGE ON SCHEMA public TO cargador;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO cargador;
