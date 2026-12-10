-- Estación 5 · Preparar la tienda para el CDC (lo haría quien administra la base)
-- 1. Permiso para leer la bitácora (WAL) por un slot de replicación
ALTER USER cargador REPLICATION;
-- 2. Que la bitácora guarde la fila completa en cambios y borrados, no solo la clave
ALTER TABLE facturas REPLICA IDENTITY FULL;
-- 3. El slot: el «separador de página» del lector en la bitácora (test_decoding la entrega como texto)
SELECT pg_create_logical_replication_slot('s5_slot', 'test_decoding');
-- Verificación
SELECT slot_name, plugin, active, confirmed_flush_lsn FROM pg_replication_slots;
