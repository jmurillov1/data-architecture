-- Estación 5 · Martes 24: un cambio normal y una venta nueva
UPDATE facturas SET total = 7.92 WHERE id_factura = 410;      -- el trigger mueve fecha_modif
INSERT INTO facturas (id_factura, id_cliente, fecha, total)
VALUES (413, 7, '2026-11-24', 5.94);                          -- alta
-- La bitácora, sin consumirla (peek)
SELECT lsn, data FROM pg_logical_slot_peek_changes('s5_slot', NULL, NULL);
