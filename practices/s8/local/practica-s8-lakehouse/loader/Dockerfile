# ============================================================
# loader/Dockerfile · la imagen de herramientas de la práctica
# Python 3.12 + DuckDB 2.0.1 (con sus extensiones ya instaladas) + pyiceberg.
# Se construye una sola vez (./run.sh up demo); los scripts se montan desde loader/.
# ============================================================
FROM python:3.12-slim
RUN pip install --no-cache-dir duckdb==2.0.1 "pyiceberg[pyarrow]==0.12.0" pandas==2.3.3
# Las extensiones de DuckDB se descargan al construir, no en clase
RUN python -c "import duckdb; c = duckdb.connect(); [c.install_extension(e) for e in ('httpfs', 'iceberg', 'avro', 'postgres_scanner')]"
WORKDIR /app
