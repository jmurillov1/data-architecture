# Arquitectura de datos · prácticas del curso

Trabajo individual de Jordan Murillo. El código de partida de cada práctica es del curso; las guías y los enunciados no se publican aquí.

| Carpeta | Práctica |
|---|---|
| `classworks/s3` | Análisis de recaudación (sesión 3) |
| `practices/b`, `practices/c` | Sesiones 1 y 3: puntos de confianza y tipos |
| `practices/d` | Sesión 4: cursor frente a CDC (Airbyte) |
| `practices/s5` | Sesión 5: cargas incrementales y CDC |
| `practices/s6` | Sesión 6: orquestación y fallos (Airflow) |
| `practices/s7` | Sesión 7: modelado dimensional |
| `practices/s8` | Sesión 8: lakehouse (RustFS, Iceberg, Lakekeeper, Airflow) |

## Sesión 8

```bash
cd practices/s8/local/practica-s8-lakehouse
./run.sh up demo      # contenedores
./run.sh seed         # fuente, lago, tablas Iceberg y almacén
./run.sh final        # tabla de decisiones con cifras
```

## Proyecto final

Está en [`final-project/`](final-project/): lakehouse de la recaudación del SRI 2025 por cantón.
