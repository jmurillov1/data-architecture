-- Tablas de la fuente
CREATE TABLE clientes (
  id          SERIAL PRIMARY KEY,           -- clave primaria: Airbyte la usa para deduplicar
  cedula      VARCHAR(13) NOT NULL,
  nombre      TEXT        NOT NULL,
  ciudad      TEXT        NOT NULL,
  email       TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()   -- el cursor de la ruta 1
);

CREATE TABLE facturas (
  id          SERIAL PRIMARY KEY,
  cliente_id  INT         NOT NULL REFERENCES clientes(id),
  numero      VARCHAR(17) NOT NULL,          -- 001-001-000000123
  estado      TEXT        NOT NULL CHECK (estado IN ('PENDIENTE','AUTORIZADA','ANULADA')),
  total       NUMERIC(10,2) NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Trigger: en cada UPDATE, updated_at pasa a la hora actual
CREATE FUNCTION fn_set_updated_at() RETURNS trigger AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_clientes_updated BEFORE UPDATE ON clientes
  FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at();
CREATE TRIGGER trg_facturas_updated BEFORE UPDATE ON facturas
  FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at();

-- Índices para que la consulta por cursor no recorra toda la tabla
CREATE INDEX idx_clientes_updated ON clientes (updated_at);
CREATE INDEX idx_facturas_updated ON facturas (updated_at);
