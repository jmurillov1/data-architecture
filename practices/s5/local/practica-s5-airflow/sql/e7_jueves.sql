-- Estación 7 · Jueves 26: llega tarde una venta del lunes 23
INSERT INTO facturas (id_factura, id_cliente, fecha, total)
VALUES (414, 10, '2026-11-23', 9.90);
SELECT id_factura, fecha, total, fecha_modif FROM facturas WHERE id_factura = 414;
