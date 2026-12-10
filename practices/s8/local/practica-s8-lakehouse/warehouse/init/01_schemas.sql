-- ============================================================
-- warehouse/init/01_schemas.sql · se ejecuta UNA vez, cuando nace la base del almacén
-- Crea los dos esquemas del almacén clásico:
--   staging → copias de la fuente, ya tipadas (lo que en el lago sería silver)
--   marts   → la estrella de la sesión 7, lista para el negocio (lo que en el lago sería gold)
-- Las tablas las llena ./run.sh warehouse (loader/load_warehouse.py).
-- ============================================================
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;
