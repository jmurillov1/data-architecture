"""Estación 6 · Tabla comparativa: cada copia del almacén frente a la tienda.

Se ejecuta dentro del contenedor de Airflow:  ./correr.sh comparar
"""
import os
from urllib.parse import urlparse

import psycopg2


def conectar(variable):
    u = urlparse(os.environ[variable])
    return psycopg2.connect(host=u.hostname, port=u.port, dbname=u.path[1:], user=u.username, password=u.password)


tienda = conectar("AIRFLOW_CONN_TIENDA").cursor()
almacen = conectar("AIRFLOW_CONN_ALMACEN").cursor()

tienda.execute("SELECT id_factura, total FROM facturas")
fuente = dict(tienda.fetchall())


def ultima_lectura(*copias):
    """Filas leídas en la última ejecución de cada copia (suma si son varias)."""
    total = 0
    for copia in copias:
        almacen.execute(
            "SELECT leidas FROM control.cargas WHERE copia = %s ORDER BY id DESC LIMIT 1", (copia,)
        )
        fila = almacen.fetchone()
        total += fila[0] if fila else 0
    return total


filas = []
for forma, tabla, copias in [
    ("Copia completa", "cc.facturas", ("cc.clientes", "cc.facturas")),
    ("Incremental por clave", "inc.facturas", ("inc.facturas",)),
    ("CDC", "cdc.facturas", ("cdc.facturas",)),
]:
    almacen.execute(f"SELECT id_factura, total FROM {tabla}")
    copia = dict(almacen.fetchall())
    distintas = sorted(i for i in set(fuente) | set(copia) if fuente.get(i) != copia.get(i))
    filas.append(
        [
            forma,
            str(ultima_lectura(*copias)),
            str(copia.get(12, "no está")),
            f"sí ({copia[16]})" if 16 in copia else "no",
            str(len(copia)),
            "✓ sí" if not distintas else "✗ no: facturas " + ", ".join(map(str, distintas)),
        ]
    )

encabezado = [
    "Forma",
    "Leyó",
    f"Factura 12 (fuente: {fuente.get(12)})",
    f"¿Está la 16? (fuente: {'sí' if 16 in fuente else 'no'})",
    f"Filas (fuente: {len(fuente)})",
    "¿Igual a la fuente?",
]
anchos = [max(len(f[i]) for f in [encabezado] + filas) for i in range(len(encabezado))]
linea = lambda f: " | ".join(c.ljust(a) for c, a in zip(f, anchos))
print(linea(encabezado))
print("-+-".join("-" * a for a in anchos))
for f in filas:
    print(linea(f))
