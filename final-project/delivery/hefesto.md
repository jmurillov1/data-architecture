## Anexo · Metodología HEFESTO

Los cuatro pasos sobre el caso. Se documentaron después de construir el lakehouse: ordenan las decisiones tomadas, no son anteriores al código.

### Paso 1 · Análisis de requerimientos

**Preguntas, indicadores y perspectivas.**

| | Pregunta | Indicador | Perspectivas |
|:-|:-------|:------|:------|
| Q1 | 10 cantones con mayor recaudación per cápita | recaudación per cápita | Cantón, Mes (año) |
| Q2 | Peso de los grandes contribuyentes por provincia | peso de grandes contribuyentes | Cantón (provincia), Contribuyente |
| Q3 | Evolución mensual de IVA y Renta | valor recaudado | Mes, Impuesto |
| Q4 | Sociedades y personas en Azuay y Cañar | valor recaudado | Cantón, Contribuyente |
| Q5 | Dinero que no se puede ubicar, y por qué | valor recaudado | Cantón reportado |

**Modelo conceptual.**

![](../docs/diagrams/hefesto-conceptual.png){width=12cm}

### Paso 2 · Análisis de la fuente

**Cómo se calcula cada indicador.**

| Indicador | Hecho | Función |
|:------|:------|:------------|
| Valor recaudado | `VALOR_RECAUDADO` del SRI | suma |
| Recaudación per cápita | valor recaudado y población del cantón | suma anual / población 2025 |
| Peso de grandes contribuyentes | valor con gran contribuyente `S`, `G` o `Q` | suma de esos / suma total |

**Correspondencias.**

| Perspectiva o indicador | Origen |
|:------|:----------------|
| Mes | SRI: `ANIO`, `MES` |
| Cantón y provincia | SRI: `CANTON`, conciliado por nombre; DPA: `DPA_CANTON`, `DPA_DESCAN`, `DPA_DESPRO` |
| Población | INEC: fila `Total` por cantón, columnas 2025 y 2026 |
| Impuesto | SRI: `GRUPO_IMPUESTO`, `SUBGRUPO_IMPUESTO`, `IMPUESTO` |
| Contribuyente | SRI: `TIPO_CONTRIBUYENTE`, `GRAN_CONTRIBUYENTE`, `CODIGO_OPERA_FAMILIA` |
| Valor recaudado | SRI: `VALOR_RECAUDADO` |

**Nivel de granularidad.** Una fila por mes, cantón, impuesto, tipo de contribuyente, gran contribuyente y sección CIIU. La fuente no trae día ni parroquia. Q5 necesita el nombre reportado, que se conserva en plata y no en oro.

**Modelo conceptual ampliado.**

| Perspectiva | Campos |
|:------|:----------------|
| Mes | año, mes, nombre del mes, trimestre |
| Cantón | código, nombre, provincia, población |
| Impuesto | nombre, grupo, subgrupo |
| Contribuyente | tipo, gran contribuyente, sección CIIU |

### Paso 3 · Modelo lógico

**Tipo de modelo:** estrella. **Tabla de hechos:** `fct_tax_collection`, con un valor aditivo (`amount`). **Dimensiones:** una por perspectiva. **Uniones:** de cada clave del hecho a su dimensión; la población se toma de la versión del cantón del año del hecho.

![](../docs/diagrams/hefesto-logical.png){width=15cm}

### Paso 4 · Integración de datos

**Carga inicial.**

1. Bronce: cada archivo se valida contra su contrato; las filas inválidas van a rechazadas con su motivo.
2. Plata: tipos correctos y código de cantón, con 6 equivalencias de nombre; lo no conciliado queda como `Sin ubicar`.
3. Oro: dimensiones, hechos sumados al grano, `gold.duckdb` y fragmentos para IA.

**Actualización.**

| Qué | Política |
|:------|:----------------|
| Recaudación | mensual: se reemplaza el mes completo; repetir la carga no cambia nada |
| DPA y población | carga completa cuando cambia el archivo |
| Población del cantón | tipo 2: una versión por año de proyección |
| Nombres, provincia y grupo del impuesto | tipo 1: se sobrescriben |
| Comprobación | controles I, M y A, y la suite de Great Expectations |
