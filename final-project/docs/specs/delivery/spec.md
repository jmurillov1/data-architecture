# Spec · `delivery` · V1

Estado: **aprobada** el 2026-12-14. Hereda de ../SPEC.md. Depende de: todos.

## 1. Objetivo

Entregar el notebook que corre desde cero y el informe `murillo_jordan_proyecto_final.pdf`.

## 2. Notebook (`final_project.ipynb`)

Clona el repo, instala las versiones de `requirements.txt`, lee `data/backup/`, ejecuta `pipeline/`, corre los controles, responde las preguntas y muestra la versión anterior y Great Expectations. No necesita Docker. Lleva botón «Abrir en Colab».

## 3. Informe

Se genera un **Word**: `delivery/report.md` → `delivery/build.sh` → `.docx` con pandoc. El estudiante ajusta la maquetación y exporta el PDF. Las capturas que falten salen marcadas como pendientes.

| Sección | Páginas |
|---|---|
| Portada | ½ |
| Caso y preguntas | ½ |
| Diagrama | 1 |
| Ficha del SRI | 1 |
| Fichas de DPA y población, resumidas | 1 |
| ADR | 1 |
| Ingesta y modelo | 2 |
| Verificación | 2 |
| Supuestos y opcionales | 1 |

El enunciado pide una página por fuente. Con tres fuentes el informe sumaría 11 y el límite es 10, así que DPA y población comparten una página. La alternativa es llevar una de esas fichas a un anexo.

HEFESTO y las salidas completas van en anexos, que no cuentan.

## 4. Comandos

```bash
uv run jupyter nbconvert --to notebook --execute final_project.ipynb --output /tmp/prueba.ipynb
delivery/build.sh
```

## 5. Controles

| Id | Pasa si |
|---|---|
| D1 | el notebook corre en un clon limpio |
| D2 | el PDF exportado tiene 10 páginas como máximo sin anexos |
| D3 | cada captura tiene debajo la línea que dice qué demuestra |
| D4 | la skill `review-delivery` responde «se puede entregar» |

## 6. Límites

- **Preguntar antes:** cualquier commit.
- **Nunca:** push, subir a Moodle, capturas simuladas o material del docente en el repo.

## 7. Éxito

- [ ] D1 a D4.
- [ ] El estudiante abrió el notebook en Colab, subió el repo y entregó en Moodle.

## Fuera de alcance

Presentación y video.
