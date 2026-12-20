"""Provoca el caso que rompe cada control de los fragmentos: todos deben salir en FALLA.

Uso, desde final-project/:  uv run python -m checks.red_cases_ai
"""
import sys

from checks.red_cases_model import sql_case

CASES = [
    ('ai', 'A1', 'falta el fragmento de Cuenca', "DELETE FROM ai_fragments WHERE canton_code = '0101'"),
    ('ai', 'A2', 'un fragmento cambia su cifra total',
     "UPDATE ai_fragments SET text = replace(text, 'Recaudación total: ', 'Recaudación total: 9') "
     "WHERE canton_code = '0101'"),
    ('ai', 'A3', 'un fragmento pierde su fuente', "UPDATE ai_fragments SET source = '' WHERE canton_code = '0101'"),
]


def main() -> None:
    ok = all([sql_case(*case) for case in CASES])
    print('\nTodos los controles se pusieron en rojo' if ok else '\nHAY UN CONTROL QUE NO PUEDE FALLAR')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
