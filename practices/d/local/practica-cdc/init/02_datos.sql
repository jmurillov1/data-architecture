SELECT setseed(0.42);   -- misma "aleatoriedad" en todas las máquinas

INSERT INTO clientes (cedula, nombre, ciudad, email, created_at, updated_at)
SELECT (1700000000 + g * 7919)::text,
       (ARRAY['Ana','Luis','María','Jorge','Carla','Diego','Sofía','Pablo','Lucía','Andrés'])[1 + g % 10]
         || ' ' || (ARRAY['Pérez','Andrade','Vásquez','Mora','Cevallos'])[1 + g % 5],
       (ARRAY['Quito','Guayaquil','Cuenca','Loja','Ambato','Manta'])[1 + g % 6],
       'cliente' || g || '@correo.ec',
       now() - make_interval(days => 30 - g),
       now() - make_interval(days => 30 - g)
FROM generate_series(1, 20) AS g;

INSERT INTO facturas (cliente_id, numero, estado, total, created_at, updated_at)
SELECT 1 + g % 20,
       '001-001-' || lpad(g::text, 9, '0'),
       CASE WHEN g % 10 = 0 THEN 'ANULADA'
            WHEN g % 4  = 0 THEN 'PENDIENTE'
            ELSE 'AUTORIZADA' END,
       round((10 + random() * 490)::numeric, 2),
       now() - make_interval(hours => 300 - g * 2),
       now() - make_interval(hours => 300 - g * 2)
FROM generate_series(1, 100) AS g;
