# Predicciones · Práctica S5 · Pista B

Escritas el 9 de diciembre de 2026, antes de ejecutar ninguna estación, a partir de la guía y de la lectura de `dags/s5_*.py` y `sql/*.sql`.

| Estación | Predicción | Porque… |
|---|---|---|
| 2 · Copia completa ×2 | `cc.facturas` tendrá 412 filas (412 distintas) | Cada carga lee la tabla entera y reemplaza la copia en una sola transacción: la segunda carga sustituye a la primera, no se suma. |
| 3 · Incremental `insert` ×2 | 1.ª carga lee 412, 2.ª lee 1; la copia tendrá 413 filas (412 distintas) | La marca inicial es 1900, así que la 1.ª trae todo. La marca queda en el mayor `fecha_modif` y el filtro es `>=`, así que la 2.ª relee la última factura (412). Con `INSERT` sin clave, esa fila se agrega otra vez. |
| 4 · Carga por clave (`merge`) ×2 | La copia tendrá 412 filas | La 2.ª carga vuelve a leer la 412, pero `ON CONFLICT (id_factura) DO UPDATE` la encuentra por su clave y la actualiza en lugar de agregarla. |
| 5 · CDC (martes 24) | La bitácora mostrará 2 cambios de facturas (U 410, I 413) y la carga leerá 2; la repetición leerá 0 | El slot guarda cada cambio desde que se creó. La foto inicial cubre lo anterior. `mover_slot` confirma la posición, así que la 2.ª ejecución no ve nada nuevo. |
| 6 · Factura 12 (miércoles 25) | Copia completa: 11.88 · Incremental: 13.86 · CDC: 11.88 | La copia completa relee todo. El incremental filtra por `fecha_modif`, que no se movió (triggers apagados). El CDC lee el `UPDATE` del WAL aunque el trigger esté apagado. |
| 6 · ¿Está la 16? | Copia completa: no · Incremental: sí · CDC: no | Una fila borrada ya no existe para un `SELECT`, así que el incremental no puede verla ni quitarla de la copia. La copia completa la deja fuera al reemplazar. El WAL anota el `DELETE`. |
| 7 · Llegada tardía (jueves 26) | Ventana 0: lunes 23 con 1 factura y 1.99. Ventana 3: 2 facturas y 11.89 | La factura 414 es del lunes 23, pero con ventana 0 solo se recalcula el día 26. Con ventana 3 se reabren del 23 al 26 y se recalcula el 23: 1.99 + 9.90 = 11.89. |
