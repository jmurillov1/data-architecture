# Práctica S6 · pista B (opcional avanzada): Airflow 3.4.0 + Postgres

Requisitos: Docker Desktop con ~4 GB de memoria libre. Puertos 5433, 5434 y 8080 libres.

    docker compose up -d                  # levanta tienda, almacén y Airflow (≈1 min)
    docker compose logs airflow | grep "Password for user"   # contraseña de admin
    docker compose exec airflow airflow dags list             # sin navegador: deben salir 5 DAG s6_…
    ./correr.sh                           # ayuda: qué hace cada opción
    ./correr.sh e1                        # fallo silencioso
    ./correr.sh e2                        # control de filas
    ./correr.sh e3                        # publicación atómica
    ./correr.sh e4                        # reintento e idempotencia
    ./correr.sh comparar                  # tabla final, avisos y bitácora
    docker compose down -v                # apagar y borrar todo

Interfaz: http://localhost:8080 (usuario admin). Cada `./correr.sh` dispara los DAG como el botón Trigger,
así que las ejecuciones (verdes y rojas) quedan visibles en la interfaz.
Windows: use WSL o Git Bash para `correr.sh`.
