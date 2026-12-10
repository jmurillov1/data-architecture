-- ============================================================
-- El almacén nace VACÍO: no tiene datos de ventas.
-- Este archivo solo crea utilidades para los ejercicios. Postgres lo ejecuta una vez,
-- automáticamente, la primera vez que se crea el contenedor warehouse.
-- Los esquemas staging y public (la estrella) los crea el DAG sales_star_etl.
-- ============================================================
CREATE SCHEMA exercises;   -- tablas de los ejercicios de clase (no tocan la estrella)
CREATE SCHEMA scd_demo;    -- la dimensión de prueba del DAG branch_region_scd

-- Tabla «qué cifra ve la gerencia»: una fila por error; repetir un ejercicio reemplaza su fila
CREATE TABLE exercises.results (position int PRIMARY KEY, error text, what_management_sees text, correct text, fix text);
CREATE FUNCTION exercises.record_result(p_position int, p_error text, p_sees text, p_correct text, p_fix text) RETURNS void LANGUAGE sql AS $$
  INSERT INTO exercises.results VALUES (p_position, p_error, p_sees, p_correct, p_fix)
  ON CONFLICT (position) DO UPDATE SET what_management_sees = excluded.what_management_sees, correct = excluded.correct, fix = excluded.fix; $$;

-- Formato de dinero para las salidas: $38 683,75
CREATE FUNCTION public.money_text(x numeric) RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT '$' || replace(replace(to_char(x, 'FM999G999D00'), ',', ' '), '.', ',') $$;
