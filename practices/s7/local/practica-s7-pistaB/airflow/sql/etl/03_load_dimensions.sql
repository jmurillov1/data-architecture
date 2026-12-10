-- ============================================================
-- 3. CARGAR (parte 1): controlar y publicar las dimensiones
-- Primero los controles: si uno falla, la carga se detiene (rojo en Airflow)
-- y la estrella publicada queda como estaba.
-- ============================================================
DO $$
DECLARE
  duplicated_keys int;  source_lines int;  fact_lines int;
  fact_total numeric;   source_total numeric;  branches_without_one_current int;
BEGIN
  -- Grano: una fila por (factura_id, linea)
  SELECT count(*) INTO duplicated_keys FROM (
    SELECT 1 FROM staging.hecho_ventas GROUP BY factura_id, linea HAVING count(*) > 1) d;
  IF duplicated_keys > 0 THEN
    RAISE EXCEPTION 'Grano no cumplido: % claves (factura_id, linea) repetidas', duplicated_keys;
  END IF;
  -- Ninguna línea se pierde ni se multiplica al unir con las dimensiones
  SELECT count(*) INTO source_lines FROM staging.factura_linea;
  SELECT count(*) INTO fact_lines   FROM staging.hecho_ventas;
  IF source_lines <> fact_lines THEN
    RAISE EXCEPTION 'Líneas: % en la fuente y % en el hecho', source_lines, fact_lines;
  END IF;
  -- El total del hecho cuadra con el total de las facturas
  SELECT sum(importe) INTO fact_total   FROM staging.hecho_ventas;
  SELECT sum(total)   INTO source_total FROM staging.factura;
  IF fact_total <> source_total THEN
    RAISE EXCEPTION 'Total: % en el hecho y % en las facturas', fact_total, source_total;
  END IF;
  -- Tipo 2: una sola versión vigente por sucursal
  SELECT count(*) INTO branches_without_one_current FROM (
    SELECT sucursal_id FROM staging.dim_sucursal GROUP BY sucursal_id HAVING sum(es_vigente::int) <> 1) x;
  IF branches_without_one_current > 0 THEN
    RAISE EXCEPTION 'dim_sucursal: % sucursales sin una sola versión vigente', branches_without_one_current;
  END IF;
END $$;

-- Publicar: dimensiones primero; el hecho se crea vacío y se llena mes a mes (parte 2)
DROP TABLE IF EXISTS public.hecho_ventas CASCADE;
DROP TABLE IF EXISTS public.dim_fecha, public.dim_cliente, public.dim_producto, public.dim_sucursal CASCADE;

CREATE TABLE public.dim_fecha    (LIKE staging.dim_fecha);    ALTER TABLE public.dim_fecha    ADD PRIMARY KEY (fecha);
CREATE TABLE public.dim_cliente  (LIKE staging.dim_cliente);  ALTER TABLE public.dim_cliente  ADD PRIMARY KEY (cliente_sk);
CREATE TABLE public.dim_producto (LIKE staging.dim_producto); ALTER TABLE public.dim_producto ADD PRIMARY KEY (producto_id);
CREATE TABLE public.dim_sucursal (LIKE staging.dim_sucursal); ALTER TABLE public.dim_sucursal ADD PRIMARY KEY (sucursal_sk);
INSERT INTO public.dim_fecha    SELECT * FROM staging.dim_fecha;
INSERT INTO public.dim_cliente  SELECT * FROM staging.dim_cliente;
INSERT INTO public.dim_producto SELECT * FROM staging.dim_producto;
INSERT INTO public.dim_sucursal SELECT * FROM staging.dim_sucursal;

CREATE TABLE public.hecho_ventas (
  factura_id  int,
  linea       int,
  fecha       date REFERENCES public.dim_fecha,
  sucursal_sk int  REFERENCES public.dim_sucursal,   -- la versión que regía ese día
  cliente_sk  int  REFERENCES public.dim_cliente,
  producto_id int  REFERENCES public.dim_producto,
  cantidad    int,                                   -- medida aditiva
  importe     numeric(12,2),                         -- medida aditiva
  PRIMARY KEY (factura_id, linea)                    -- el grano
);
