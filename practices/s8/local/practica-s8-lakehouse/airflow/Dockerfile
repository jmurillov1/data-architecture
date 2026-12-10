# ============================================================
# airflow/Dockerfile · la imagen de Airflow de la práctica
# Airflow 3.4.0 + lo que usan las tareas: DuckDB 2.0.1, pyiceberg y las extensiones de DuckDB.
# Se construye UNA vez (./run.sh up airflow, la primera vez, con internet). Después, las tareas no
# descargan nada: la clase funciona aunque la red sea mala.
# ============================================================
FROM apache/airflow:3.4.0
# apache-airflow==3.4.0 en la misma línea: pip no puede cambiar la versión de Airflow por accidente
RUN pip install --no-cache-dir "apache-airflow==3.4.0" duckdb==2.0.1 "pyiceberg[pyarrow]==0.12.0"
# Las extensiones de DuckDB se descargan al construir, en /home/airflow/.duckdb, no en clase
RUN python -c "import duckdb; c = duckdb.connect(); [c.install_extension(e) for e in ('httpfs', 'iceberg', 'avro')]"
