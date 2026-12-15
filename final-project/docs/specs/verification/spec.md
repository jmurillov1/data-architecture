# Spec · `verification` · V1

Estado: **aprobada** el 2026-12-14. Hereda de ../SPEC.md. Depende de: `data-model`.

## 1. Objetivo

Demostrar que las cifras son correctas y responder las preguntas. Cubre la pieza 6 y el opcional de Great Expectations.

El usuario es un analista de planificación de un gobierno provincial (supuesto).

## 2. Preguntas de negocio (`checks/questions.sql`)

Q1 a Q4 leen oro. Q5 lee plata, porque oro no guarda el nombre de cantón que reportó el SRI.

| Id | Pregunta | Respuesta esperada | Regla de cálculo |
|---|---|---|---|
| Q1 | 10 cantones con mayor recaudación per cápita 2025 | 10 filas | suma anual / población 2025; sin `Sin ubicar` |
| Q2 | Peso de los grandes contribuyentes por provincia | una fila por provincia | monto con `large_taxpayer` en `S`, `G`, `Q` / total |
| Q3 | IVA frente a Renta por mes | 12 filas | `tax_group` = `IMPUESTO AL VALOR AGREGADO` e `IMPUESTO A LA RENTA GLOBAL` |
| Q4 | Sociedades frente a personas naturales en Azuay y Cañar | una fila por cantón | provincia tomada del DPA |
| Q5 | Dinero sin ubicar y por qué | una fila por nombre reportado | filas con `canton_code` 0000 |

Cada respuesta lleva una línea que la interpreta.

## 3. Informe de controles

`checks.run` reúne los controles de cada módulo (I1 a I6, M1 a M9) e imprime id, esperado, obtenido y estado. Sale con error si alguno falla. Cada control se muestra una vez en verde y, para los que van al PDF, también en rojo.

## 4. Great Expectations

Suite sobre `silver/collection`:

- sin nulos en las columnas del grano y en `amount`
- `amount` mayor o igual a 0
- `large_taxpayer` y `taxpayer_type` en su lista
- `month` entre 1 y 12
- `canton_code` presente en el DPA o `0000`
- grano único

Pasa con los datos reales. Falla con `checks/fixtures/bad_batch.csv` (un nulo, un monto negativo, un código inexistente y un duplicado). Se entrega el reporte del fallo.

## 5. Recuadro del asistente

Se elige de `docs/notes/assistant-errors.md` el error que más habría dañado una decisión, con qué afirmó, cómo se detectó y cómo se corrigió. Candidato actual: la conciliación por provincia y cantón.

## 6. Comandos

```bash
uv run python -m checks.run
uv run python -m checks.run --questions
uv run python -m checks.gx_suite
uv run python -m checks.gx_suite --bad-batch    # debe fallar
```

## 7. Archivos

`checks/run.py`, `checks/questions.sql`, `checks/gx_suite.py`, `checks/fixtures/`.

## 8. Límites

- **Siempre:** las consultas de control se confirman en git antes que el código que verifican.
- **Preguntar antes:** cambiar una pregunta o su regla de cálculo.
- **Nunca:** editar un resultado a mano o relajar una expectativa para que pase.

## 9. Éxito

- [x] Q1 a Q5 respondidas con las filas esperadas.
- [ ] La suite pasa con los datos reales y falla con el lote roto por las cuatro razones.
- [ ] El recuadro cita un error registrado cuando ocurrió.

## Fuera de alcance

Tableros y alertas automáticas.

## Abierto

- La API de Great Expectations 1.25.0 se comprueba en el paquete instalado antes de escribir la suite.
