-- ============================================================
-- 3. CARGAR (parte 2): publicar un mes del hecho
-- El DAG ejecuta este archivo una vez por mes, en orden,
-- para que en pgweb se vea cómo se llena hecho_ventas.
-- %(month)s es el primer día del mes que se carga (lo pasa el DAG).
-- ============================================================
INSERT INTO public.hecho_ventas
SELECT * FROM staging.hecho_ventas
WHERE date_trunc('month', fecha) = %(month)s;
