# Proyecto final · Fundamentos de Arquitectura de Datos

Lakehouse Delta (bronce, plata, oro) sobre la recaudación del SRI 2025, conciliada con el DPA y la población del INEC.
Qué se construye: `docs/specs/` (la general es `SPEC.md`; cada módulo, en su carpeta; el mapa en capability-map.md). Orden de trabajo: `docs/plan.md`. Entrega: 17 de diciembre de 2026.

Las skills de `.claude/skills/` solo se cargan si Claude Code arranca en esta carpeta.

## Skills del curso en este proyecto

Se escribieron para la «plataforma lite» (dbt, `./run.sh`, ERP). Aquí vale su método, no sus comandos ni sus rutas.

| Skill del curso | Aquí se aplica como |
|---|---|
| `escribir-un-contrato` | `contracts/<source>.yml`: columnas, tipos, obligatorias, valores admitidos. Si una carga lo rompe, se detiene y el contrato no se relaja sin preguntar |
| `modelar-en-gold` | la ficha de la tabla antes del SQL (junto con `gold-modeling`) |
| `tests-dbt` | cada control es una promesa a quien usa la tabla y se ve fallar; se escribe en `checks/` o en Great Expectations |
| `diagnosticar-una-corrida` | comparar cifras capa por capa y arreglar en el origen |
| `revisar-un-cambio` | antes de dar por hecha una tarea: ejecutarla y decir qué no se comprobó (junto con `review-delivery`) |
| `agregar-una-tabla` | una fuente nueva pide ficha, contrato y control antes del código |

## Reglas

- Responder en español.
- Nombres de carpetas y archivos en inglés. Excepción: el PDF de entrega, `murillo_jordan_proyecto_final.pdf`, que exige el enunciado.
- Capas: bronce guarda el archivo tal como llegó; plata solo lee bronce; oro solo lee plata.
- Toda carga es idempotente: reemplaza el mes (`replace_where`), no agrega a ciegas.
- Los controles se escriben y se confirman en git antes del código que verifican.
- Ningún resultado se da por bueno sin el control que habría podido fallar.
- Lo que se afirme sobre una API (deltalake, Great Expectations, Airflow, DuckDB) se comprueba en su documentación o en el paquete instalado.
- Cada error del asistente se anota en `docs/notes/assistant-errors.md` cuando ocurre. No se reconstruye ni se inventa al final.
- El notebook corre de principio a fin desde cero y sin Docker. Docker y Airflow son una capa aparte que usa el mismo `pipeline/`.
- Seguridad: ASVS 5.0.0 nivel 2 con las skills de shipsafe. SQL parametrizado, sin secretos en git, puertos en 127.0.0.1.
- El push lo hace el usuario.

## Verificación

Estos comandos valen cuando exista lo que ejecutan (ver `docs/plan.md`).

```bash
uv sync
uv run python -m pipeline.run            # carga; repetirla no cambia el destino
uv run python -m checks.run           # los controles de todos los módulos
uv run jupyter nbconvert --to notebook --execute final_project.ipynb --output /tmp/prueba.ipynb
docker compose -f docker/compose.yaml config -q
```
