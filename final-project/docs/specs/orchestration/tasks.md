# Tasks · `orchestration`

- [ ] **O-1 · Postgres como fuente**
  - Listo cuando: la tabla se carga desde el respaldo y existe un usuario de solo lectura
  - Verificar: conteo de 696 289 filas; un `INSERT` del usuario de lectura falla
  - Archivos: `docker/compose.yaml`, `.env.example`, `init/`
- [ ] **O-2 · Lectura desde Postgres**
  - Listo cuando: devuelve el mismo texto que el archivo
  - Verificar: I6 en verde y en rojo al alterar un valor
  - Archivos: `pipeline/sources.py`, `checks/bronze.sql`
- [ ] **O-3 · Airflow y DAG**
  - Listo cuando: el DAG importa sin errores y termina en verde
  - Verificar: O1 y O3
  - Archivos: `docker/airflow/Dockerfile`, `docker/dags/sri_lakehouse.py`, `compose.yaml`
- [ ] **O-4 · Reintento y capturas**
  - Listo cuando: bronce falla una vez y la corrida termina en verde
  - Verificar: O2; capturas de `compose ps`, consulta, Graph y log
  - Archivos: `evidence/screenshots/`
