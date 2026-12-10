-- Al terminar: borrar el slot. Mientras exista, Postgres guarda toda la bitácora que nadie confirmó.
SELECT pg_drop_replication_slot('s5_slot');
SELECT count(*) AS slots_restantes FROM pg_replication_slots;
