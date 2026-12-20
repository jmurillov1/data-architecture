# Arquitectura de datos

Trabajo individual de Jordan Murillo para el curso Fundamentos de Arquitectura de Datos. El código de partida de cada práctica es del curso; las guías y los enunciados no se publican aquí.

## Proyecto final

[`final-project/`](final-project/) es un lakehouse Delta (bronce, plata y oro) sobre la recaudación del SRI 2025, conciliada con la codificación de cantones y la población del INEC.

[Abrir el notebook en Colab](https://colab.research.google.com/github/jmurillov1/data-architecture/blob/main/final-project/final_project.ipynb)

## Prácticas

| Sesión | Carpeta | Tema |
|---|---|---|
| 1 | [`practices/b`](practices/b/) | Puntos de pérdida de confianza |
| 3 | [`practices/c`](practices/c/) | Tipos que se rompen y se reparan |
| 3 | [`classworks/s3`](classworks/s3/) | Análisis de recaudación |
| 4 | [`practices/d`](practices/d/) | Cursor frente a CDC (Airbyte) |
| 5 | [`practices/s5`](practices/s5/) | Cargas incrementales y CDC |
| 6 | [`practices/s6`](practices/s6/) | Orquestación y fallos (Airflow) |
| 7 | [`practices/s7`](practices/s7/) | Modelado dimensional |
| 8 | [`practices/s8`](practices/s8/) | Lakehouse (RustFS, Iceberg, Lakekeeper, Airflow) |

### Ejecutar la sesión 8

```bash
cd practices/s8/local/practica-s8-lakehouse
./run.sh up demo      # contenedores
./run.sh seed         # fuente, lago, tablas Iceberg y almacén
./run.sh final        # tabla de decisiones con cifras
```
