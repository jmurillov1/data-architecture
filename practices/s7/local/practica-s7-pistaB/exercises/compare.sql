\echo '== Qué cifra ve la gerencia: cada error y su corrección'
SELECT error, what_management_sees AS lo_que_ve, correct AS correcto, fix AS correccion FROM exercises.results ORDER BY position;
