"""Muestra las tablas de cada capa con sus filas y columnas.

Uso, desde final-project/:  uv run python -m pipeline.show_layers
"""
from pipeline import delta
from pipeline.config import LAKE


def main() -> None:
    con = delta.connect()
    print(f'{"capa":<8} {"tabla":<22} {"filas":>9}  columnas (sin las de control)')
    for layer in ('bronze', 'silver', 'gold'):
        for path in sorted((LAKE / layer).iterdir()):
            if not delta.exists(path):
                continue
            columns = [r[0] for r in con.execute('DESCRIBE SELECT * FROM delta_scan(?)', [str(path)]).fetchall()]
            rows = con.execute('SELECT count(*) FROM delta_scan(?)', [str(path)]).fetchone()[0]
            names = [c for c in columns if not c.startswith('_')]
            shown = ', '.join(names[:5]) + (f' y {len(names) - 5} más' if len(names) > 5 else '')
            print(f'{layer:<8} {path.name:<22} {rows:>9}  {shown}')


if __name__ == '__main__':
    main()
