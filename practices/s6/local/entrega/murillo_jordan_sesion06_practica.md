---
title: "Práctica S6 · Pista B · Qué pasa cuando algo falla"
---

**Nombre y apellido:** Jordan Murillo · **Fecha:** 9 de diciembre de 2026  
**Guía:** «Práctica S6 · Pista B (Airflow)» (Postgres 16 y Airflow 3.4.0 en Docker)

## Resumen

Ejecuté la carga nocturna de facturas de la tienda como DAG de Airflow y la rompí de tres maneras: la API responde vacío, la conexión se corta a mitad de la carga y una falla pasajera obliga a reintentar. Escribí las siete predicciones antes de ejecutar (`evidencia/predicciones.md`) y acerté las siete. Lo correcto para el 23 de noviembre son 40 facturas.

| Escenario | Sin controles | Con controles |
|---|---|---|
| API caída (responde vacío) | 0 | 40 · control de filas |
| Corte a mitad de la carga | 20 | 40 · staging y publicación atómica |
| Falla pasajera + reintento | 60 | 40 · carga por clave |

En los tres casos de la columna izquierda la ejecución o terminó en verde (0 y 60) o avisó solo a `#datos-tienda` (20): el gerente abre el tablero a las 8:00 con una cifra creíble y equivocada. El orquestador sabe si una tarea terminó, no si el dato tiene sentido.

## Estación 1 · Fallo silencioso

- **Predicción:** verde y 0 facturas, porque una página vacía significa «no hay más»: extraer no distingue «no hay más facturas» de «la API no respondió», y cargar borra el día y escribe cero.
- **Resultado:** acerté.

```
S6 | extraer: 0 filas leídas de la API
S6 | Bitácora: s6_e1_silencioso · leídas 0 · escritas 0 · ÉXITO (verde)
S6 | TABLERO 8:00 · ventas del 2026-11-23: 0 facturas · $0
S6 | Estado de la ejecución en Airflow: success (verde)
```

Ninguna tarea lanzó error, así que no hubo nada que reintentar ni avisar. La señal estaba en la bitácora (`leídas 0`) y nadie la comparó con lo esperado.

## Estación 2 · Control de filas

- **Predicción E2a:** rojo con aviso y el tablero conserva 40, porque `controlar` calcula 0 % de lo esperado (menor que 50 %) y falla antes de `cargar`.
- **Predicción E2b:** verde con aviso y 30 facturas, porque 30 / 40,1 = 75 % cae entre 50 y 80 %: alerta, pero publica.
- **Resultado:** acerté las dos.

```
S6 | control: leídas 0 · esperadas ≈ 40.1 · 0%
S6 | TABLERO 8:00 · ventas del 2026-11-23: 40 facturas · $2428.61
S6 | >>> AVISO a #datos-tienda: s6_e2_control 2026-11-23: 'controlar' falló: solo 0 filas, menos del 50 % de lo esperado: se detiene la carga
S6 | Estado de la ejecución en Airflow: failed (rojo)

S6 | control: leídas 30 · esperadas ≈ 40.1 · 75%
S6 | >>> AVISO a #datos-tienda: ... llegaron 30 filas (75% de lo esperado); se publica y se revisa
S6 | TABLERO 8:00 · ventas del 2026-11-23: 30 facturas · $1702.67
```

El mismo fallo de la estación 1 ahora es ruidoso. El caso del 75 % deja el tablero en 30: es una decisión de negocio (ver la especificación).

## Estación 3 · Publicación atómica

- **Predicción E3a:** el tablero ve 20, porque la carga ya borró el día y escribió las páginas 1 y 2 en autocommit antes del corte.
- **Predicción E3b:** el tablero ve 40, porque el corte ocurre en `escribir_staging`, una tabla que el tablero no lee; `auditar` y `publicar` no corren.
- **Resultado:** acerté las dos.

```
S6 | Bitácora: s6_e3_publicacion · leídas 20 · escritas 20 · FALLÓ (rojo)
S6 | TABLERO 8:00 · ventas del 2026-11-23: 20 facturas · $1138.97      (E3a, directa)

S6 | Bitácora: s6_e3_publicacion · leídas 20 · escritas 0 · FALLÓ (rojo)
S6 | TABLERO 8:00 · ventas del 2026-11-23: 40 facturas · $2428.61      (E3b, staging)

S6 | auditoría: 40 filas · 0 duplicadas · 0 inválidas                  (E3c, noche normal)
S6 | TABLERO 8:00 · ventas del 2026-11-23: 40 facturas · $2428.61
```

En E3a sí hubo aviso, pero fue a `#datos-tienda`, y el gerente vio 20 facturas sin advertencia. La diferencia entre 20 y 40 no está en evitar el fallo, sino en dónde se escribe mientras se carga.

## Estación 4 · Reintento e idempotencia

- **Predicción E4a:** 60, porque el primer intento dejó 20 filas, el reintento repite la tarea completa y agrega 40 sin mirar la clave.
- **Predicción E4b:** 40, porque el upsert por `id_factura` actualiza las 20 existentes e inserta las 20 nuevas.
- **Resultado:** acerté las dos.

```
S6 | ✗ la tarea 'extraer_y_cargar' (intento 1) falló → ConnectionError: tiempo de espera agotado en la página 3
S6 | Bitácora: s6_e4_reintento · leídas 40 · escritas 40 · ÉXITO (verde) en el intento 2
S6 | TABLERO 8:00 · ventas del 2026-11-23: 60 facturas · $3567.58      (E4a, agregar)
S6 | TABLERO 8:00 · ventas del 2026-11-23: 40 facturas · $2428.61      (E4b, por clave)
```

En la pista B la bitácora cuenta solo el intento final (40 leídas, 40 escritas), por eso en E4a dice 40 y el tablero tiene 60. La bitácora y el tablero no son el mismo dato: en E4a ninguno de los dos avisa del duplicado. No hubo aviso porque el aviso solo salta si fallan todos los intentos.

## Tabla final: salida de `./correr.sh comparar`

```
         escenario          |              diseno               | facturas
----------------------------+-----------------------------------+----------
 API caída (responde vacío) | sin controles                     |        0
 API caída (responde vacío) | con control de filas              |       40
 Corte a mitad de la carga  | sin controles                     |       20
 Corte a mitad de la carga  | con staging y publicación atómica |       40
 Falla pasajera + reintento | carga que agrega sin clave        |       60
 Falla pasajera + reintento | carga por clave (idempotente)     |       40

        dag        | leidas | escritas | segundos | estado
-------------------+--------+----------+----------+------------------------------
 s6_e1_silencioso  |     40 |       40 |      1.1 | ÉXITO (verde)
 s6_e1_silencioso  |      0 |        0 |      1.1 | ÉXITO (verde)
 s6_e2_control     |      0 |        0 |      1.1 | FALLÓ (rojo)
 s6_e2_control     |     30 |       30 |      2.1 | ÉXITO (verde)
 s6_e3_publicacion |     20 |       20 |      0.1 | FALLÓ (rojo)
 s6_e3_publicacion |     20 |        0 |      0.1 | FALLÓ (rojo)
 s6_e3_publicacion |     40 |       40 |      2.1 | ÉXITO (verde)
 s6_e4_reintento   |     40 |       40 |      0.1 | ÉXITO (verde) en el intento 2
 s6_e4_reintento   |     40 |       40 |      0.1 | ÉXITO (verde) en el intento 2
```

Salida completa, con avisos y horas, en `evidencia/comparar.txt`.

## Estación 5 · Especificación de fallos (carga de facturas)

| Pregunta | Decisión |
|---|---|
| Qué se espera | Unas 40 facturas por noche (promedio de los 7 días anteriores, ≈ 40,1). La carga corre a las 2:00 y termina antes de las 2:10. En la bitácora de la práctica dura entre 0,1 y 2,1 s; en producción acepto hasta 5 min antes de alertar. |
| Qué detiene la carga | Menos del 50 % de lo esperado (menos de 20 facturas): casi siempre es una API caída o vacía, y publicar sería borrar el día. También detienen: `id_factura` repetido en lo extraído, total ≤ 0, fecha de otro día, una columna obligatoria que desaparece y `total` que llega como texto. En todos los casos no se toca la tabla publicada. |
| Qué solo alerta | Entre 50 y 80 % (de 20 a 32 facturas): se publica y se avisa; lo revisa el ingeniero de datos de guardia el mismo día antes de las 10:00. También alerta una duración mayor a 5 min o una columna nueva en la fuente (se ignora y se anota). |
| A quién se avisa | Detención: mensaje en `#datos-tienda` y correo al ingeniero de datos de guardia (Jordan Murillo). Alerta del 50–80 %: solo `#datos-tienda`. Si a las 7:30 la carga sigue detenida y sin resolver, correo a la gerencia comercial, porque el gerente no lee `#datos-tienda`. |
| Cómo se publica | Se escribe primero en `staging_ventas`; el tablero nunca la lee. La auditoría revisa filas, duplicados por `id_factura` e inválidas (total ≤ 0 o fecha de otro día). Solo si pasa, `publicar` borra e inserta el día dentro de una transacción (`BEGIN … COMMIT`). |
| Reintentos | 2 reintentos con 5 min de espera, porque las caídas de la API suelen durar minutos. Es seguro porque la carga es por clave: `INSERT … ON CONFLICT (id_factura) DO UPDATE`, y la publicación reemplaza el día completo en una transacción. Los errores de datos (control, auditoría) no se reintentan: repetirlos no cambia el resultado. |
| Qué ve el consumidor si falla | La versión anterior completa del tablero, con una advertencia visible «datos al 22 de noviembre». Nunca una cifra a medias ni un cero sin explicación. |
| Backfill | Se recarga sin pedir permiso hasta 3 días hacia atrás (ventana de reapertura de la S5: los pagos con tarjeta se confirman hasta 3 días después). Más de 3 días requiere aprobación del ingeniero de guardia. Si cambian cifras que la gerencia ya vio, se avisa a la gerencia comercial con el antes y el después. |
| Cambio de esquema | Se acepta una columna nueva (se ignora y se avisa en `#datos-tienda`). Detienen la carga: una columna que desaparece, o un cambio de tipo como `total` en texto. |

## Cinco líneas

1. **Fallo silencioso:** la API caída devolvió una página vacía, que la carga leyó como «no hay más facturas», así que borró el día y escribió cero en verde → lo resuelve un control que compara las filas leídas con lo esperado.
2. **Control de filas:** con 0 filas (0 % de lo esperado) la tarea `controlar` falla antes de `cargar` y el tablero conserva sus 40; con 75 % publica y avisa → lo resuelve el umbral de 50 % que detiene y el de 80 % que alerta.
3. **Publicación atómica:** la carga directa borró el día y escribió página por página en autocommit, así que el corte dejó 20 facturas visibles → lo resuelve escribir en staging, auditar y publicar en una sola transacción.
4. **Reintento:** el reintento repite la tarea completa; sin clave, las 20 filas del primer intento se sumaron a las 40 del segundo y quedaron 60 → lo resuelve la carga por clave `id_factura`, que vuelve idempotente el reintento.
5. **Conclusión:** en los tres escenarios sin controles la ejecución terminó en verde o avisó a un canal que el gerente no lee, y el dato malo llegó igual al tablero; el orquestador sabe si la tarea terminó, no si el dato tiene sentido, así que los controles (filas, staging, clave) tienen que estar en la carga.
