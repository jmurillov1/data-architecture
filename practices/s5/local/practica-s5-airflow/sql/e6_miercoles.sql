-- Estación 6 · Miércoles 25: un cambio silencioso y un borrado
SET session_replication_role = replica;   -- así trabaja el script de soporte: con los triggers apagados
UPDATE facturas SET total = 11.88 WHERE id_factura = 12;      -- fecha_modif NO se mueve
RESET session_replication_role;
DELETE FROM facturas WHERE id_factura = 16;                   -- anulada y borrada
SELECT id_factura, total, fecha_modif FROM facturas WHERE id_factura IN (12, 16);
