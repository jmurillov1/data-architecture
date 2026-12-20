"""Control de oro que necesita ejecutar la demostración de versiones. Se escribió antes que el pipeline.

Interfaz que exige:
    pipeline.time_travel.demonstrate(lake) -> {'before': versión, 'after': versión}
    Versiones de gold/fct_tax_collection antes y después de la corrección de marzo.
    Al terminar, el lago vuelve a tener los datos originales.
"""
import importlib
import shutil
import tempfile
from pathlib import Path

import duckdb

from pipeline.config import LAKE

QUERY = """
SELECT coalesce(a.month, b.month) FROM
    (SELECT month, sum(amount) AS total FROM delta_scan(?, version=?) GROUP BY 1) AS a
    FULL JOIN (SELECT month, sum(amount) AS total FROM delta_scan(?, version=?) GROUP BY 1) AS b USING (month)
WHERE a.total IS DISTINCT FROM b.total ORDER BY 1
"""


def check_previous_version():
    """M8: entre las dos versiones solo cambia marzo, y al final queda el original."""
    time_travel = importlib.import_module('pipeline.time_travel')
    with tempfile.TemporaryDirectory() as tmp:
        lake = Path(tmp) / 'lake'
        shutil.copytree(LAKE, lake)
        fact = str(lake / 'gold/fct_tax_collection')
        con = duckdb.connect()
        con.execute('INSTALL delta; LOAD delta')
        total = 'SELECT sum(amount) FROM delta_scan(?)'
        original = con.execute(total, [fact]).fetchone()[0]
        versions = time_travel.demonstrate(lake)
        changed = [r[0] for r in con.execute(QUERY, [fact, versions['before'], fact, versions['after']]).fetchall()]
        restored = con.execute(total, [fact]).fetchone()[0] == original
    return ([3], True), (changed, restored)


CHECKS = [('M8', 'entre las dos versiones solo cambia marzo', check_previous_version)]
