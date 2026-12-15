# Plan · `orchestration`

Spec: `spec.md`. Depende de: `ingestion` y `data-model`.

## Enfoque

Primero Postgres y la lectura desde él, comparada con el archivo. Después Airflow, que solo llama funciones ya probadas.

Orden: Postgres → `PostgresSource` → Airflow y DAG → reintento.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Airflow tarda en levantar o falta memoria | partir del compose de `practices/s8` |
| Puertos ocupados por otras prácticas | revisar antes de levantar, sin parar contenedores ajenos |
| Se acaba el tiempo | este módulo es opcional: se hace después de lo obligatorio |
