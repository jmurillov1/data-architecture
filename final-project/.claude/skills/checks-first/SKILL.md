---
name: checks-first
description: "Cómo escribir controles de datos antes del código y demostrar que pueden fallar. Úsela con pedidos como «escribe los controles», «agrega una expectativa de Great Expectations», «¿cuadra?» o antes de generar cualquier paso del pipeline."
---

# Controles antes del código

1. Escriba el control en `checks/` con el resultado esperado, antes del paso que verifica.
2. Confírmelo en un commit propio: es la prueba de que se escribió antes.
3. Ejecútelo sin el pipeline: debe fallar.
4. Después del pipeline debe pasar.
5. Provoque el caso que lo rompe (un duplicado, una suma alterada) y confirme que se pone en rojo.

No se relaja un umbral para que pase. Si el umbral estaba mal, se escribe el motivo y se anota en `docs/notes/assistant-errors.md` si lo propuso el asistente.
