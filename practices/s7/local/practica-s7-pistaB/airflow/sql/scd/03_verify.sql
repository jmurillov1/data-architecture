-- Controles de una dimensión con historia: si fallan, la tarea termina en rojo.
DO $$
DECLARE without_one_current int; overlapping int;
BEGIN
  SELECT count(*) INTO without_one_current FROM (
    SELECT sucursal_id FROM scd_demo.dim_sucursal GROUP BY sucursal_id HAVING sum(es_vigente::int) <> 1) x;
  SELECT count(*) INTO overlapping FROM scd_demo.dim_sucursal a JOIN scd_demo.dim_sucursal b
    ON a.sucursal_id = b.sucursal_id AND a.sucursal_sk < b.sucursal_sk
   AND a.vigente_desde <= b.vigente_hasta AND b.vigente_desde <= a.vigente_hasta;
  IF without_one_current > 0 OR overlapping > 0 THEN
    RAISE EXCEPTION 'Sucursales sin una sola versión vigente: % · intervalos solapados: %', without_one_current, overlapping;
  END IF;
END $$;
