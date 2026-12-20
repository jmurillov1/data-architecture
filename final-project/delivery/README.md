# Informe

`./build.sh` genera el PDF de entrega, `murillo_jordan_proyecto_final.pdf`, con el diseño de `preview.css`, y una copia editable en Word (con otra maquetación: el que se entrega es el PDF).

## Capturas

Guardar en `screenshots/` con estos nombres y volver a ejecutar `./build.sh`. Los comandos se ejecutan desde `final-project/`; para `load.png`, borrar antes la carpeta `lake/`.

| Archivo | Qué capturar |
|---|---|
| `load.png` | el final de `uv run python -m pipeline.run` ejecutado dos veces seguidas |
| `layers.png` | `uv run python -m pipeline.show_layers` |
| `gx.png` | `uv run python -m checks.gx_suite --bad-batch` |
| `fragments.png` | `uv run python -m pipeline.ai_fragments` |
| `checks.png` | `uv run python -m checks.run` |
| `red.png` | `uv run python -m checks.red_cases_model` |
| `time_travel.png` | `uv run python -m pipeline.time_travel` |

Las mismas salidas aparecen en el notebook, así que también se pueden capturar desde Colab.

Las imágenes actuales se generaron el 2026-12-20 a partir de las salidas reales del notebook ejecutado en un clon limpio; las líneas recortadas quedan indicadas u omitidas (valores esperado/obtenido y avisos de cada caso provocado).
