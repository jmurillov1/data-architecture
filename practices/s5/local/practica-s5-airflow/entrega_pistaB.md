# Práctica S5 · Pista B · Entrega

**Nombre y apellido:**

Antes de ejecutar cada estación, escriba qué espera ver con un «porque…». Después, anote si coincidió.
Pegue las salidas tal como las mostró la terminal (bloques de código).

## Estación 1 · Matriz de ingesta

| Pregunta | `clientes` | `facturas` |
|---|---|---|
| ¿Qué decisión apoya? | Campañas de la semana | Ventas del día para la gerencia |
| ¿Cada cuánto? (frescura) | 1 día | 1 hora |
| ¿Cómo se trae? | ? | ? |
| ¿Cómo evita duplicados? | Carga por clave `id_cliente` | ? |
| ¿Llegadas tardías? | No aplica | ? |
| ¿ETL o ELT? | ? | ELT |

## Estación 2 · Copia completa

- Predicción: después de la segunda carga, `cc.facturas` tendrá ___ filas, porque ___.
- Resultado:

## Estación 3 · Incremental ×2, agregando sin revisar

- Predicción: la primera carga leerá ___ filas y la segunda ___; la copia tendrá ___ filas, porque ___.
- Resultado:

## Estación 4 · Carga por clave

- Predicción: la copia tendrá ___ filas, porque ___.
- Resultado:

## Estación 5 · CDC

- Predicción: la bitácora mostrará ___ cambios de facturas y la carga leerá ___, porque ___.
- Resultado:

## Estación 6 · Cambio y borrado

| Forma | Factura 12 | ¿Está la 16? | Porque… |
|---|---|---|---|
| Copia completa | | | |
| Incremental por clave | | | |
| CDC | | | |

Salida de `./correr.sh comparar`:

```
(pegar aquí)
```

## Estación 7 · Llegada tardía

- Predicción: con ventana 0, el lunes 23 quedará en ___ facturas y ___; con ventana 3, en ___ y ___, porque ___.
- Resultado:

## Estación 8 · ADR-001 · Carga de facturas

- **Decisión:**
- **Alternativa considerada (y por qué se descarta, citando dos filas de la tabla comparativa):**
- **Qué cuesta revertirla (qué se deshace, quién se entera, cuánto tarda):**
