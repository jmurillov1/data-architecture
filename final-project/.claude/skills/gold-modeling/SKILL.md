---
name: gold-modeling
description: "Cómo diseñar o cambiar una tabla de la capa oro: primero la ficha (pregunta, grano, clave, entradas, historia por atributo) y después el SQL. Úsela con pedidos como «arma la estrella», «agrega una dimensión», «¿es SCD 1 o 2?» o «quiero responder otra pregunta»."
---

# Modelar en oro

## 1. Ficha antes del SQL

```text
¿Qué pregunta de docs/specs/ contesta?
Nombre
Grano: «una fila por …» (una frase; si necesita dos frases, son dos tablas)
Clave
Lee de (solo plata)
Historia por atributo: tipo 1 o tipo 2, y por qué
```

## 2. SQL

- Cada cálculo vive en un solo sitio; los agregados suman, no recalculan.
- La clave de una dimensión tipo 2 incluye su vigencia; el hecho se une a la versión vigente en su periodo.

## 3. Comprobación

- El grano es único en la tabla.
- La suma de la medida en oro es igual a la de plata.
- Ningún `join` pierde ni duplica filas: se compara el conteo antes y después.
