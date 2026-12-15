# Spec · `orchestration` · V1

Estado: **aprobada** el 2026-12-14. Hereda de ../SPEC.md. Depende de: `ingestion` y `data-model`.

## 1. Objetivo

Ejecutar el mismo `pipeline/` desde Airflow leyendo de Postgres, con un reintento visible. Opcionales: orquestación (+4) e infraestructura (+4). El notebook no depende de este módulo.

### Decisiones

| Tema | Decisión |
|---|---|
| Orquestador | Airflow 3, tomando como referencia el compose de `practices/s8` |
| Fuente | Postgres con la tabla `tax_collection`, todas las columnas en texto, cargada desde la copia de respaldo |
| Fallo | parámetro `fail_once` del DAG: bronce falla solo en el primer intento |

## 2. DAG `sri_lakehouse`

`bronze` → `silver` → `gold` → `checks`, con parámetro `month` (1 a 12) y `fail_once`. `retries=2` con espera corta. Cada tarea llama a una función de `pipeline/`; el DAG no contiene reglas de negocio ni consulta nada al importarse.

## 3. Comandos

```bash
cp docker/.env.example docker/.env      # completar las claves
docker compose -f docker/compose.yaml config -q
docker compose -f docker/compose.yaml up -d --wait
docker compose -f docker/compose.yaml exec airflow airflow dags list-import-errors
docker compose -f docker/compose.yaml exec airflow airflow dags trigger sri_lakehouse --conf '{"month": 3, "fail_once": true}'
docker compose -f docker/compose.yaml down
```

## 4. Archivos

`docker/compose.yaml`, `docker/.env.example`, `docker/airflow/Dockerfile`, `docker/init/`, `docker/dags/sri_lakehouse.py`.

## 5. Controles

| Id | Pasa si |
|---|---|
| O1 | no hay errores de importación |
| O2 | con `fail_once`, `bronze` falla una vez y la corrida termina en verde |
| O3 | repetir la corrida del mismo mes no cambia conteos ni sumas |
| I6 | archivo y Postgres dan el mismo hash por mes |

## 6. Límites

- **Siempre:** puertos en `127.0.0.1`, imágenes con versión fija, la ingesta usa un usuario de Postgres de solo lectura.
- **Preguntar antes:** borrar volúmenes o tocar contenedores de otras prácticas.
- **Nunca:** claves en `compose.yaml` o en git.

## 7. Éxito

- [ ] O1 a O3 e I6 en verde.
- [ ] Capturas: `docker compose ps`, consulta a Postgres, vista Graph y log con el reintento.

## Fuera de alcance

Programación automática, alertas y despliegue en la nube.
