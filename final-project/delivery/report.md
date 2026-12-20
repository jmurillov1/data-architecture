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

**Entorno:** computadora propia, con Python y DuckDB (sin Docker ni nube).

Repositorio: <https://github.com/jmurillov1/data-architecture/tree/main/final-project>

Notebook: <https://colab.research.google.com/github/jmurillov1/data-architecture/blob/main/final-project/final_project.ipynb>

:::

## 1. Caso y preguntas

Un analista de planificación de un gobierno provincial (usuario supuesto) necesita comparar la recaudación de impuestos de 2025 entre cantones, ajustada por población, y saber que las cifras son correctas. Hoy tendría un archivo del SRI de 696 289 filas, con nombres de cantón que no siempre coinciden con la codificación oficial y sin población para comparar.

Por eso se usan tres fuentes: la recaudación que publica el SRI, el clasificador geográfico (DPA) del INEC, que da el código oficial de cada cantón, y las proyecciones de población del INEC, que permiten calcular el valor por habitante. El SRI trae el cantón solo por nombre, así que hay que conciliarlo con el DPA antes de unir la población.

El resultado debe responder cinco preguntas:

1. ¿Cuáles son los 10 cantones con mayor recaudación per cápita?
2. ¿Qué parte de la recaudación de cada provincia aportan los grandes contribuyentes?
3. ¿Cómo evolucionan mes a mes el IVA y el Impuesto a la Renta?
4. En Azuay y Cañar, ¿cuánto recaudan las sociedades frente a las personas naturales?
5. ¿Cuánto dinero no se puede ubicar en un cantón, y por qué?

**Requisito no funcional.** Cada mes debe estar en la capa oro a más tardar el día 20 del mes siguiente, a las 08:00, y cargar un mes (51 000 a 64 000 filas) debe tardar menos de 2 minutos. La carga completa desde cero tardó 9,9 s en mi computadora, dentro de ese límite. El plazo del día 20 depende de cuándo publique el SRI y no se ha podido comprobar.

{{pagebreak}}

## 2. Arquitectura

![](../docs/diagrams/context.png){width=16cm}

*Contexto: quién usa el resultado y de qué fuentes llegan los datos.*

![](../docs/diagrams/containers.png){width=10cm}

*Contenedores: el flujo de cada fuente por bronce, plata y oro hasta el consumo.*

El pipeline lee una copia de las fuentes guardada en el repositorio, para que cualquiera pueda repetir los resultados. Bronce valida cada archivo contra su contrato, plata asigna el código de cantón y oro arma la estrella. Las preguntas 1 a 4 se consultan sobre oro y la 5 sobre plata, que conserva el nombre de cantón que reportó el SRI.

{{pagebreak}}

## 3. Ficha de fuente · Recaudación del SRI 2025

Cada campo lleva su marca: verificado con consulta o supuesto. Ninguno está verificado con el responsable, porque no hubo contacto con el SRI.

| Campo | Afirmación | Marca |
|:---|:------------|:---|
| Tipo | CSV anual de datos abiertos (`|`, latin1, coma decimal) | Verificado con consulta |
| Ingesta | incremental por `MES`, reemplazando el mes; las entregas mensuales se simulan | Supuesto |
| Volumen | 696 289 filas, 100 MB, de 51 283 a 64 223 por mes; total 21 500 870 934,42 | Verificado con consulta |
| Clave natural | año, mes, provincia, cantón, impuesto, tipo, gran contribuyente, familia: 0 duplicados | Verificado con consulta en este archivo |
| Columna de cambio | no existe | Verificado con consulta |
| Tipo de borrado | sin marca; una fila retirada solo se ve comparando publicaciones | Supuesto |
| Atributos que cambian | el valor de un mes publicado puede corregirse | Supuesto |

**Calidad observada.** Sin nulos ni negativos. `GRAN_CONTRIBUYENTE` no es sí/no (`NO`, `S`, `G`, `Q`). 8 nombres de cantón no coinciden con el DPA, entre ellos `QUITO`: juntos son el 47,4 % del dinero. En 64 059 filas la provincia no corresponde al cantón.

| Supuesto | Qué se rompe si es falso |
|:---|:---|
| El SRI corrige meses publicados | el historial de Delta pierde su motivo |
| Cada mes se publica antes del día 20 del mes siguiente (una sola observación) | no se cumple el requisito de frescura |
| `CANTON` es el lugar de recaudación, no el de la actividad | el per cápita premia a cantones con sedes de empresas |

**Lo que una sola descarga no puede verificar.** Que el SRI corrija meses ya publicados. Para comprobarlo habría que comparar dos publicaciones del mismo año, y de él depende la elección del lakehouse.

{{pagebreak}}

## 4. Ficha de fuente · Clasificador geográfico (DPA) del INEC

Cada campo lleva su marca: verificado con consulta o supuesto. Ninguno está verificado con el responsable, porque no hubo contacto con el INEC.

| Campo | Afirmación | Marca |
|:---|:------------|:---|
| Tipo de fuente | catálogo de referencia en hoja de cálculo, hoja `CANTONES` | Verificado con consulta |
| Patrón de ingesta | carga completa (snapshot) | Supuesto |
| Volumen y crecimiento | 221 cantones en 2022; 225 en 2026 | Verificado con consulta |
| Clave natural | código de cantón de 4 dígitos | Verificado con consulta |
| Columna de cambio | no existe; cada versión es un archivo anual | Verificado con consulta |
| Tipo de borrado | ninguno entre 2022 y 2026 | Verificado con consulta, solo para ese periodo |
| Atributos que cambian | se añaden códigos; ningún nombre cambió entre 2022 y 2026 | Verificado con consulta |

**Calidad observada.**

Sin nulos. `BOLÍVAR` y `OLMEDO` existen en dos provincias: el nombre solo no identifica un cantón.

| Supuesto | Qué se rompe si es falso |
|:---|:---|
| La versión 2022 sirve para la recaudación de 2025 | un cantón nuevo quedaría en `Sin ubicar` |
| Un código nunca se reutiliza para otro cantón | la historia mezclaría dos cantones |
| No habrá borrados | un hecho antiguo se quedaría sin dimensión |

{{pagebreak}}

## 4 (continuación). Ficha de fuente · Proyecciones de población del INEC (Rev. 2024)

Cada campo lleva su marca: verificado con consulta o supuesto. Ninguno está verificado con el responsable, porque no hubo contacto con el INEC.

| Campo | Afirmación | Marca |
|:---|:------------|:---|
| Tipo de fuente | tabulado en hoja de cálculo (hoja 3.1), con filas de título y totales | Verificado con consulta |
| Patrón de ingesta | carga completa (snapshot) de un extracto | Supuesto |
| Volumen y crecimiento | 22 559 filas: 221 cantones por 102 filas de edad, más 17 de total y pie | Verificado con consulta |
| Clave natural | código de cantón y edad | Verificado con consulta |
| Columna de cambio | no existe; cambia la revisión completa | Supuesto |
| Tipo de borrado | no aplica: cada revisión reemplaza a la anterior | Supuesto |
| Atributos que cambian | la población por año (columnas 2010 a 2035); una revisión nueva puede cambiar todas | Verificado con consulta (por año); supuesto (entre revisiones) |

**Calidad observada.**

- La fila `Total` es igual a la suma de las edades en los 221 cantones. Sumar ambas duplica la población.
- Los códigos coinciden con los del DPA 2022.
- Las filas sin código de cantón se descartan: un total nacional y pie de hoja.

| Supuesto | Qué se rompe si es falso |
|:---|:---|
| Son proyecciones, no un conteo, y sirven como denominador | el per cápita tendría más error del que aparenta, sobre todo en cantones pequeños |
| La Revisión 2024 sigue vigente | el per cápita usaría una cifra superada |
| La población residente es el denominador adecuado | los cantones con muchas empresas parecen recaudar más por habitante |

{{pagebreak}}

## 5. Decisión de almacenamiento (ADR)

**Contexto.** 696 289 filas del SRI (100 MB), una entrega por mes, dos fuentes del INEC y un consumidor principal. El SRI publica un archivo por año que puede volver a publicar. Con este volumen, tanto un warehouse como un lakehouse bastan en rendimiento, así que la elección depende de si hace falta conservar versiones.

**Decisión.** Lakehouse en Delta: bronce, plata y oro, con una copia de oro en `gold.duckdb` para consultar.

**Requisito que la justifica.** Poder reprocesar un solo mes y **consultar cuánto sumaba antes**. Se apoya en que el SRI corrige meses publicados, **que es un supuesto sin verificar**: solo se comprobó que los archivos de 2021 y 2022 se reemplazaron en agosto de 2023, no que cambiaran cifras.

**Alternativa considerada.** Warehouse en un archivo DuckDB, con *staging* y estrella. También reemplaza un mes en una transacción; lo que no da por sí solo es la versión anterior, que habría que guardar en tablas de auditoría.

**Costo medido.** Una librería más (`deltalake`, 133 MB instalada). Cada dato vive en bronce, plata, oro y `gold.duckdb`: 26 MB en 42 archivos Parquet tras la primera carga. Dos salidas que hay que mantener iguales.

**Riesgo.** Las versiones viejas se acumulan: tras las pruebas el lago pasó a 30 MB y 54 archivos. Sin `vacuum` crece sin límite; con retención corta se pierde justo la historia que motivó la decisión.

**Qué cuesta revertirla.** Las consultas sobre oro no cambian, porque ya se materializa en DuckDB. Habría que reescribir la escritura de las capas, la preparación de los controles y la demostración de versiones, y se perdería el historial.

**La alternativa sería mejor si** el SRI nunca corrigiera meses publicados, o si varios usuarios necesitaran consultar y escribir a la vez con permisos por usuario.

{{pagebreak}}

## 6. Ingesta y modelo

**Modo de carga.** El SRI es incremental por mes: cada carga reemplaza la partición completa, de modo que una corrección entra sin duplicar filas ni tocar los otros meses. DPA y población son carga completa, porque son pequeños y cambian poco. Cada fila se valida contra un contrato (`contracts/*.yml`): columnas de más detienen el mes; una fila inválida va a rechazadas con su motivo. Cada capa guarda una huella de sus entradas y, si no cambió, no escribe.

| Capa | Regla |
|:--|:---------|
| Bronce | el archivo tal como llegó, en texto |
| Plata | solo lee bronce: tipos correctos y código de cantón |
| Oro | solo lee plata y la referencia validada: estrella |

La prueba de que no se duplica es ejecutar la carga dos veces:

{{capture:load|La primera ejecución escribe los meses y la segunda no escribe nada: la carga es idempotente.}}

{{capture:layers|Las tres capas existen como tablas Delta: bronce conserva lo recibido, plata tiene las mismas filas y oro es la estrella.}}

**Conciliación del cantón.** Por nombre normalizado contra el DPA, más 6 equivalencias (`seeds/canton_aliases.csv`). La provincia sale del DPA; la que reporta el SRI solo desempata `BOLÍVAR` y `OLMEDO`. Lo que no se puede ubicar queda como `Sin ubicar`.

**Grano.** Una fila por mes, cantón, impuesto, tipo de contribuyente, gran contribuyente y sección CIIU, con el valor recaudado. Es el detalle más fino que permiten responder las preguntas sin bajar a la provincia que reporta el SRI. La población es tipo 2 porque el per cápita de un año debe usar la población de ese año; los nombres son tipo 1 porque un cambio de escritura no altera ninguna cifra.

| Tabla | Filas | Atributos | Historia (SCD) |
|:----|:--|:------|:-----|
| `fct_tax_collection` | 623 518 | `amount` | |
| `dim_canton` | 444 | nombre, provincia | tipo 1: correcciones de escritura |
| | | población | **tipo 2**: versiones 2025 y 2026; cada hecho usa la de su año |
| `dim_tax` | 143 | grupo, subgrupo | tipo 1: interesa la clasificación vigente |
| `dim_taxpayer` | 181 | tipo, gran contribuyente, sección | sin historia |
| `dim_month` | 12 | nombre, trimestre | sin historia |

`dim_canton` tiene 221 cantones y `Sin ubicar`, por dos versiones. Las dos salen de la misma publicación del INEC: el proceso no detecta cambios entre publicaciones.

{{pagebreak-pdf}}

## 7. Verificación

Cada control compara un valor esperado con el obtenido. Se confirmaron en git antes del código que verifican, para que no se ajustaran a sus resultados; el orden se puede revisar en el historial del repositorio y en el notebook.

| Control | Esperado | Obtenido |
|:------------|:---|:---|
| por mes, recibidas = aceptadas + rechazadas | 0 meses distintos | 0 |
| bronce tiene todas las filas | 696 289 | 696 289 |
| recarga sin cambios, fila mala rechazada, columna extra detiene | cumple | cumple |
| plata = bronce, mes por mes | 0 | 0 |
| oro = plata = fuente | 21 500 870 934,42 | 21 500 870 934,42 |
| una versión vigente por cantón | 0 | 0 |
| grano sin duplicados | 0 | 0 |
| dinero sin ubicar ≤ 0,5 % | sí | sí |
| todo hecho tiene sus dimensiones | 0 | 0 |
| `gold.duckdb` = Delta | 0 | 0 |
| una corrección de marzo solo cambia marzo | marzo | marzo |
| población = suma de edades | 0 | 0 |
| fragmentos para IA: uno por cantón, cifras iguales a oro, con fuente y clasificación | 0 | 0 |

{{capture:checks|Los 17 controles pasan sobre los datos construidos.}}

{{capture:red|Al provocar a propósito el error que vigilan, los controles de plata y oro salen en rojo: pueden fallar.}}

{{pagebreak}}

### Respuestas a las preguntas de negocio

| Pregunta | Respuesta |
|:-|:-----------|
| Per cápita | El Pangui 30 167 USD y Yantzaza 16 006; Quito 3 546. En los dos primeros la minería aporta más del 90 %, así que la cifra refleja dónde se registra la recaudación y no lo que paga cada habitante |
| Grandes contribuyentes | Zamora Chinchipe 94,1 %, Guayas 60,7 %, Pichincha 50,6 %, Azuay 44,0 %; 0,0 % en nueve provincias. Zamora depende de muy pocos contribuyentes, un riesgo para planificar |
| IVA y Renta | IVA entre 764,5 y 1 107,6 millones por mes; la Renta llega a 1 026,5 en abril y supera al IVA, probablemente por el plazo de la declaración anual (no verificado) |
| Sociedades y personas | las sociedades recaudan más en los 22 cantones; Cuenca, 828,1 frente a 72,8 millones; en Chordeleg la diferencia es mucho menor, 682 frente a 516 mil |
| Sin ubicar | cerca del 0,01 %, casi todo `NO TIENE`, así que la conciliación no altera las comparaciones |

::: {.box}

**Lo que el asistente generó y era falso.** El diseño inicial cruzaba cada cantón por nombre **dentro de la misma provincia** que reporta el SRI. **Se detectó** perfilando antes de programar: quedaba sin ubicar el 47,456 % del dinero, porque la provincia no siempre corresponde al cantón y 8 nombres difieren del DPA. **Se corrigió** cruzando por nombre, tomando la provincia del DPA y añadiendo equivalencias. Un control exige que lo no ubicado no pase del 0,5 %: sin el alias de `QUITO` sale en rojo.

:::

{{pagebreak}}

## 8. Supuestos y opcionales

Estos son los supuestos que no se pudieron verificar y lo que dejaría de ser cierto si fallan.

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

{{capture:fragments|Cada fragmento es trazable a su fuente; tres controles comprueban que sus cifras coinciden con oro.}}

**Opcional: metodología HEFESTO.** Los cuatro pasos completos están en el anexo.

{{pagebreak}}

{{hefesto}}
