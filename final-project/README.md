# Recaudación del SRI 2025 por cantón

Lakehouse Delta (bronce, plata y oro) que concilia la recaudación del SRI con la codificación de cantones (DPA) y la población del INEC, para comparar cantones en total y por habitante.

[Abrir el notebook en Colab](https://colab.research.google.com/github/jmurillov1/data-architecture/blob/main/final-project/final_project.ipynb)

## Ejecutar

El proyecto se construyó y se ejecutó en computadora propia, una de las dos opciones que admite el enunciado. El enlace de Colab es una alternativa para ejecutarlo sin instalar nada.

Python 3.12 y [uv](https://docs.astral.sh/uv/). No necesita Docker.

```bash
uv sync
uv run python -m pipeline.run              # carga; repetirla no cambia nada
uv run python -m checks.run                # controles de datos
uv run python -m checks.run --questions    # las cinco preguntas de negocio
uv run python -m checks.gx_suite           # Great Expectations sobre plata
uv run python -m pipeline.time_travel      # versión anterior en Delta (corrección simulada)
delivery/build.sh                          # informe en PDF y Word (necesita pandoc y wkhtmltopdf)
```

## Carpetas

| Carpeta | Contenido |
|---|---|
| `pipeline/` | carga a bronce, plata, oro y fragmentos para IA |
| `checks/` | controles en SQL y Python, y los casos que los hacen fallar |
| `contracts/` | contrato de cada fuente |
| `data/` | [copia de las fuentes](data/backup/README.md) y corrección simulada |
| `seeds/` | equivalencias de nombres de cantón |
| `docs/` | [decisión de almacenamiento, fichas, diagramas y specs](docs/README.md) |
| `delivery/` | fuente del informe |

## Alcance

No se hicieron los opcionales de Airflow, Docker con Postgres ni el servidor MCP. Sus specs quedan en `docs/specs/` como trabajo pendiente.
