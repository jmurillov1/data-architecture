# Plan · `ai-consumption`

Spec: `spec.md`. Depende de: `data-model`.

## Enfoque

Primero probar que el servidor MCP funciona con la versión de DuckDB, porque puede obligar a cambiarla. Después los fragmentos.

Orden: prueba de MCP → controles → fragmentos → consulta por MCP.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| El servidor MCP no abre archivos de DuckDB 2.0.1 | la prueba se adelanta, antes de generar `gold.duckdb` definitivo |
| La solo lectura no se cumple | A4 intenta escribir y debe fallar |
