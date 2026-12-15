# Tasks · `verification`

- [ ] **V-1 · Preguntas Q1 a Q5**
  - Listo cuando: cada una devuelve las filas esperadas y tiene una línea que la interpreta
  - Verificar: `uv run python -m checks.run --questions`
  - Archivos: `checks/questions.sql`, `checks/run.py`
- [ ] **V-2 · Informe de controles**
  - Listo cuando: imprime id, esperado, obtenido y estado, y sale con error si algo falla
  - Verificar: un control en verde y otro forzado en rojo
  - Archivos: `checks/run.py`
- [ ] **V-3 · Great Expectations**
  - Listo cuando: pasa con los datos reales y falla con el lote roto por cuatro razones
  - Verificar: `uv run python -m checks.gx_suite --bad-batch`
  - Archivos: `checks/gx_suite.py`, `checks/fixtures/bad_batch.csv`, `pyproject.toml`
- [ ] **V-4 · Recuadro del asistente**
  - Listo cuando: cita un error registrado cuando ocurrió, con causa y corrección
  - Verificar: coincide con `docs/notes/assistant-errors.md`
  - Archivos: `delivery/report.md`
