---
pagetitle: "Recaudación del SRI 2025 por cantón"
lang: es
---

::: {.cover}

# Recaudación del SRI 2025 por cantón

**Proyecto final · Fundamentos de Arquitectura de Datos**

Jordan Murillo · diciembre de 2026

**Caso:** recaudación de impuestos 2025 por cantón, ajustada por población.

**Elección:** lakehouse (Delta), no warehouse.

Notebook: <https://colab.research.google.com/github/jmurillov1/data-architecture/blob/proyecto-final/final-project/final_project.ipynb>

:::

## 1. Caso y preguntas

Un analista de planificación de un gobierno provincial necesita comparar la recaudación de impuestos de 2025 entre cantones, ajustada por población, y confiar en que las cifras son correctas. Fuentes: la recaudación que publica el SRI, el clasificador geográfico (DPA) del INEC y sus proyecciones de población. El SRI trae el cantón **solo por nombre**, así que hay que conciliarlo.

1. ¿Cuáles son los 10 cantones con mayor recaudación per cápita?
2. ¿Qué parte de la recaudación de cada provincia aportan los grandes contribuyentes?
3. ¿Cómo evolucionan mes a mes el IVA y el Impuesto a la Renta?
4. En Azuay y Cañar, ¿cuánto recaudan las sociedades frente a las personas naturales?
5. ¿Cuánto dinero no se puede ubicar en un cantón, y por qué?

**Requisito no funcional.** El mes M está en oro el día 20 del mes M+1 a las 08:00, y cargar un mes (51 000 a 64 000 filas) tarda menos de 2 minutos. La carga completa desde cero tardó 9,9 s en el equipo de desarrollo.

{{pagebreak}}

## 2. Arquitectura

![](../docs/diagrams/context.png){width=16cm}

*Contexto: quién usa el resultado y de qué fuentes llegan los datos.*

![](../docs/diagrams/containers.png){width=10cm}

*Contenedores: el flujo de cada fuente por bronce, plata y oro hasta el consumo.*

{{pagebreak}}

## 3. Ficha de fuente · Recaudación del SRI 2025

Marcas: **[C]** verificado con consulta, **[R]** verificado con el responsable, **[S]** supuesto. No hubo contacto con el SRI, así que no hay marcas [R].

| Campo | Afirmación | Marca |
|:---|:------------|:---|
| Tipo | CSV anual de datos abiertos (`|`, latin1, coma decimal) | [C] |
| Ingesta | incremental por `MES`, reemplazando el mes; las entregas mensuales se simulan | [S] |
| Volumen | 696 289 filas, 100 MB, de 51 283 a 64 223 por mes; total 21 500 870 934,42 | [C] |
| Clave natural | año, mes, provincia, cantón, impuesto, tipo, gran contribuyente, familia: 0 duplicados | [C] en este archivo |
| Columna de cambio | no existe | [C] |
| Tipo de borrado | sin marca; una fila retirada solo se ve comparando publicaciones | [S] |
| Atributos que cambian | el valor de un mes publicado puede corregirse | [S] |

**Calidad observada.** Sin nulos ni negativos. `GRAN_CONTRIBUYENTE` no es sí/no (`NO`, `S`, `G`, `Q`). 8 nombres de cantón no coinciden con el DPA, entre ellos `QUITO`: juntos son el 47,4 % del dinero. En 64 059 filas la provincia no corresponde al cantón.

| Supuesto | Qué se rompe si es falso |
|:---|:---|
| El SRI corrige meses publicados | el historial de Delta pierde su motivo |
| El mes M se publica antes del día 20 de M+1 (una sola observación) | no se cumple el requisito de frescura |
| `CANTON` es el lugar de recaudación, no el de la actividad | el per cápita premia a cantones con sedes de empresas |

{{pagebreak}}

## 4. Ficha de fuente · Clasificador geográfico (DPA) del INEC

Marcas: **[C]** verificado con consulta, **[S]** supuesto. Ningún campo se verificó con el responsable.

| Campo | Afirmación | Marca |
|:---|:------------|:---|
| Tipo de fuente | catálogo de referencia en hoja de cálculo, hoja `CANTONES` | [C] |
| Patrón de ingesta | carga completa (snapshot) | [S] |
| Volumen y crecimiento | 221 cantones en 2022; 225 en 2026 | [C] |
| Clave natural | código de cantón de 4 dígitos | [C] |
| Columna de cambio | no existe; cada versión es un archivo anual | [C] |
| Tipo de borrado | ninguno entre 2022 y 2026 | [C], solo para ese periodo |
| Atributos que cambian | se añaden códigos; ningún nombre cambió entre 2022 y 2026 | [C] |

**Calidad observada.**

Sin nulos. `BOLÍVAR` y `OLMEDO` existen en dos provincias (D2): el nombre solo no identifica un cantón.

| Supuesto | Qué se rompe si es falso |
|:---|:---|
| La versión 2022 sirve para la recaudación de 2025 | un cantón nuevo quedaría en `Sin ubicar` |
| Un código nunca se reutiliza para otro cantón | la historia mezclaría dos cantones |
| No habrá borrados | un hecho antiguo se quedaría sin dimensión |

{{pagebreak}}

## 4. Ficha de fuente · Proyecciones de población del INEC (Rev. 2024)

Marcas: **[C]** verificado con consulta, **[S]** supuesto. Ningún campo se verificó con el responsable.

| Campo | Afirmación | Marca |
|:---|:------------|:---|
| Tipo de fuente | tabulado en hoja de cálculo (hoja 3.1), con filas de título y totales | [C] |
| Patrón de ingesta | carga completa (snapshot) de un extracto | [S] |
| Volumen y crecimiento | 22 559 filas: 221 cantones por 102 filas de edad, más 17 de total y pie | [C] |
| Clave natural | código de cantón y edad | [C] |
| Columna de cambio | no existe; cambia la revisión completa | [S] |
| Tipo de borrado | no aplica: cada revisión reemplaza a la anterior | [S] |
| Atributos que cambian | la población por año (columnas 2010 a 2035); una revisión nueva puede cambiar todas | [C] (por año); [S] (entre revisiones) |

**Calidad observada.**

- La fila `Total` es igual a la suma de las edades en los 221 cantones (P4). Sumar ambas duplica la población.
- Los códigos coinciden con los del DPA 2022 (P5).
- Las filas sin código de cantón se descartan: un total nacional y pie de hoja (P2).

| Supuesto | Qué se rompe si es falso |
|:---|:---|
| Son proyecciones, no un conteo, y sirven como denominador | el per cápita tendría más error del que aparenta, sobre todo en cantones pequeños |
| La Revisión 2024 sigue vigente | el per cápita usaría una cifra superada |
| La población residente es el denominador adecuado | los cantones con muchas empresas parecen recaudar más por habitante |

{{pagebreak}}

## 5. Decisión de almacenamiento (ADR)

**Contexto.** 696 289 filas del SRI (100 MB), una entrega por mes, dos fuentes del INEC y un consumidor principal. El SRI publica un archivo por año que puede volver a publicar.

**Decisión.** Lakehouse en Delta: bronce, plata y oro, con una copia de oro en `gold.duckdb` para consultar.

**Requisito que la justifica.** Poder reprocesar un solo mes y **consultar cuánto sumaba antes**. Se apoya en que el SRI corrige meses publicados, **que es un supuesto sin verificar**: solo se comprobó que los archivos de 2021 y 2022 se reemplazaron en agosto de 2023, no que cambiaran cifras.

**Alternativa considerada.** Warehouse en un archivo DuckDB, con *staging* y estrella. También reemplaza un mes en una transacción; lo que no da por sí solo es la versión anterior, que habría que guardar en tablas de auditoría.

**Costo medido.** Una librería más (`deltalake`, 133 MB instalada). Cada dato vive en bronce, plata, oro y `gold.duckdb`: 26 MB en 42 archivos Parquet tras la primera carga. Dos salidas que hay que mantener iguales.

**Riesgo.** Las versiones viejas se acumulan: tras las pruebas el lago pasó a 30 MB y 54 archivos. Sin `vacuum` crece sin límite; con retención corta se pierde justo la historia que motivó la decisión.

**Qué cuesta revertirla.** Las consultas sobre oro no cambian, porque ya se materializa en DuckDB. Habría que reescribir la escritura de las capas, la preparación de los controles y la demostración de versiones, y se perdería el historial.

**La alternativa sería mejor si** el SRI nunca corrigiera meses publicados, o si varios usuarios necesitaran consultar y escribir a la vez con permisos por usuario.

{{pagebreak}}

## 6. Ingesta y modelo

**Modo de carga.** El SRI es incremental por mes: cada carga reemplaza la partición completa. DPA y población son carga completa. Cada fila se valida contra un contrato (`contracts/*.yml`): columnas de más detienen el mes; una fila inválida va a rechazadas con su motivo. Cada capa guarda una huella de sus entradas y, si no cambió, no escribe.

| Capa | Regla |
|:--|:---------|
| Bronce | el archivo tal como llegó, en texto |
| Plata | solo lee bronce: tipos correctos y código de cantón |
| Oro | solo lee plata y la referencia validada: estrella |

**Ejecutar dos veces no cambia nada.**

{{capture:load|La primera ejecución escribe los meses y la segunda no escribe nada: la carga es idempotente.}}

{{capture:layers|Las tres capas existen como tablas Delta: bronce conserva lo recibido, plata tiene las mismas filas y oro es la estrella.}}

**Conciliación del cantón.** Por nombre normalizado contra el DPA, más 6 equivalencias (`seeds/canton_aliases.csv`). La provincia sale del DPA; la que reporta el SRI solo desempata `BOLÍVAR` y `OLMEDO`. Lo que no se puede ubicar queda como `Sin ubicar`.

**Grano.** Una fila por mes, cantón, impuesto, tipo de contribuyente, gran contribuyente y sección CIIU, con el valor recaudado.

| Tabla | Filas | Atributos | Historia (SCD) |
|:----|:--|:------|:-----|
| `fct_tax_collection` | 623 518 | `amount` | |
| `dim_canton` | 444 | nombre, provincia | tipo 1: correcciones de escritura |
| | | población | **tipo 2**: versiones 2025 y 2026; cada hecho usa la de su año |
| `dim_tax` | 143 | grupo, subgrupo | tipo 1: interesa la clasificación vigente |
| `dim_taxpayer` | 181 | tipo, gran contribuyente, sección | sin historia |
| `dim_month` | 12 | nombre, trimestre | sin historia |

`dim_canton` tiene 221 cantones y `Sin ubicar`, por dos versiones. Las dos salen de la misma publicación del INEC: el proceso no detecta cambios entre publicaciones.

{{pagebreak}}

## 7. Verificación

Los controles se confirmaron en git **antes** del código: bronce en `c274b1c` (código en `5cdb062`) y plata y oro en `2d5875e` (código en `7e01753`).

| Id | Control | Esperado | Obtenido |
|:-|:---------|:--|:--|
| I1 | por mes, recibidas = aceptadas + rechazadas | 0 meses distintos | 0 |
| I2 | bronce tiene todas las filas | 696 289 | 696 289 |
| I3-I5 | recarga sin cambios, fila mala rechazada, columna extra detiene | cumple | cumple |
| M1 | plata = bronce, mes por mes | 0 | 0 |
| M2 | oro = plata = fuente | 21 500 870 934,42 | 21 500 870 934,42 |
| M3 | una versión vigente por cantón | 0 | 0 |
| M4 | grano sin duplicados | 0 | 0 |
| M5 | dinero sin ubicar ≤ 0,5 % | sí | sí |
| M6 | todo hecho tiene sus dimensiones | 0 | 0 |
| M7 | `gold.duckdb` = Delta | 0 | 0 |
| M8 | una corrección de marzo solo cambia marzo | marzo | marzo |
| M9 | población = suma de edades | 0 | 0 |
| A1-A3 | fragmentos para IA: uno por cantón, cifras iguales a oro, con fuente y clasificación | 0 | 0 |

{{capture:checks|Los 17 controles pasan sobre los datos construidos.}}

{{capture:red|Al provocar el error que vigila cada control, sale en rojo: los controles pueden fallar.}}

| Pregunta | Respuesta |
|:-|:-----------|
| Per cápita | El Pangui 30 167 USD y Yantzaza 16 006; Quito 3 546. En los dos primeros la minería aporta más del 90 %: mide dónde se registra la recaudación |
| Grandes contribuyentes | Zamora Chinchipe 94,1 %, Guayas 60,7 %, Pichincha 50,6 %, Azuay 44,0 %; 0,0 % en nueve provincias |
| IVA y Renta | IVA entre 764,5 y 1 107,6 millones por mes; la Renta llega a 1 026,5 en abril y supera al IVA |
| Sociedades y personas | las sociedades recaudan más en los 22 cantones; Cuenca, 828,1 frente a 72,8 millones |
| Sin ubicar | cerca del 0,01 %, casi todo `NO TIENE` |

::: {.box}

**Lo que el asistente generó y era falso.** El diseño inicial cruzaba cada cantón por nombre **dentro de la misma provincia** que reporta el SRI. **Se detectó** perfilando antes de programar: quedaba sin ubicar el 47,456 % del dinero, porque la provincia no siempre corresponde al cantón y 8 nombres difieren del DPA. **Se corrigió** cruzando por nombre, tomando la provincia del DPA y añadiendo equivalencias. El control M5 lo vigila: sin el alias de `QUITO` sale en rojo.

:::

{{pagebreak}}

## 8. Supuestos y opcionales

| Supuesto | Qué se rompe si es falso |
|:-----|:-----|
| El SRI corrige meses publicados | la razón principal del ADR; ganaría el warehouse |
| El SRI publica antes del día 20 | el requisito de frescura |
| Las entregas mensuales se pueden simular | la prueba de carga no representa a la fuente |
| El cantón es fiable y la provincia no | la recaudación por provincia |
| `CANTON` es donde se recauda | la lectura del per cápita |
| Las proyecciones sirven como denominador | la precisión del per cápita |
| Un solo usuario consulta a la vez | un archivo `gold.duckdb` no bastaría |

### Opcional: versión anterior en Delta

Con una corrección **simulada** (IVA de Cuenca de marzo +10 %), marzo pasó de 1 998 732 066,86 a 2 002 424 621,80. La versión anterior siguió consultable y luego se restauró el original.

{{capture:time_travel|Delta permite consultar cuánto sumaba marzo antes de la corrección simulada.}}

### Opcional: Great Expectations sobre plata

La suite (15 expectativas, escrita después de construir plata) pasa sobre las 696 289 filas. Un lote roto a propósito falla por cuatro razones: un nulo, un monto negativo, un cantón inexistente y un duplicado.

{{capture:gx|La suite detiene el lote roto: cuatro expectativas en rojo, una por cada defecto.}}

### Opcional: capa oro para IA

`ai_fragments` tiene un texto por cantón (221) con fuente, fecha y clasificación, armado desde oro con una plantilla, sin modelo de lenguaje.

{{capture:fragments|Cada fragmento es trazable a su fuente; los controles A1 a A3 comprueban que sus cifras coinciden con oro.}}

**Opcional: metodología HEFESTO.** Los cuatro pasos completos están en el anexo.

{{pagebreak}}

{{hefesto}}
