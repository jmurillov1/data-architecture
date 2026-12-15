# ADR 0001 · Lakehouse con Delta para la recaudación por cantón

Estado: **borrador**, pendiente de tu validación · 2026-12-14

**Contexto.** 696 289 filas del SRI (100 MB en CSV), una entrega por mes, dos fuentes del INEC y un consumidor principal: un analista de planificación provincial. El SRI publica un archivo por año que puede volver a publicar.

**Decisión.** Lakehouse en Delta: bronce (lo recibido), plata (tipado y conciliado) y oro (estrella), con una copia de oro en `gold.duckdb` para consultar.

**Requisito que la justifica.** Poder reprocesar un solo mes y **consultar cuánto sumaba antes**. Se apoya en que el SRI corrige meses ya publicados, **que es un supuesto sin verificar**: solo se comprobó que los archivos de 2021 y 2022 se reemplazaron en agosto de 2023, no que cambiaran cifras.

**Alternativa considerada.** Warehouse en un archivo DuckDB, con *staging* y estrella. También reemplaza un mes en una transacción; lo que no da por sí solo es la versión anterior, que habría que guardar en tablas de auditoría.

**Costo.** Medido aquí:
- Una librería más, `deltalake`, de 133 MB instalada.
- Cada dato vive en bronce, plata, oro y `gold.duckdb`: 26 MB en 42 archivos Parquet tras la primera carga.
- Dos salidas que hay que mantener iguales (controles M7).

**Riesgo.** Las versiones viejas se acumulan: tras las pruebas de corrección el lago pasó a 30 MB y 54 archivos. Si nadie ejecuta `vacuum` crece sin límite, y si se ejecuta con poca retención se pierde justo la historia que motivó la decisión.

**Qué cuesta revertirla.** Oro ya se materializa en DuckDB y las consultas no cambian. Habría que reescribir la escritura de las capas (`bronze.py`, `silver.py`, `gold.py`, `delta.py`), la preparación de los controles y la demostración de versiones, y se perdería el historial acumulado.

**La alternativa sería mejor si** el SRI nunca corrigiera meses publicados (o bastara con la cifra vigente), o si varios usuarios necesitaran consultar y escribir a la vez con permisos por usuario.

## Supuestos

| Supuesto | Qué se rompe si es falso |
|---|---|
| El SRI corrige meses publicados | la razón principal de esta decisión; ganaría el warehouse |
| El SRI publica el mes M antes del día 20 de M+1 (una sola observación, un día 17) | el requisito de frescura no se cumple |
| Las entregas mensuales se pueden simular partiendo el archivo anual | la prueba de carga por mes no representa a la fuente real |
| El cantón del SRI es fiable y la provincia no | la recaudación por provincia sale mal atribuida |
| `CANTON` es donde se recauda, no donde ocurre la actividad | el per cápita premia a los cantones con sedes de empresas y con minería |
| Las proyecciones del INEC sirven como denominador | el per cápita tiene más error del que aparenta |
| Un solo usuario consulta a la vez | un archivo `gold.duckdb` no bastaría |
