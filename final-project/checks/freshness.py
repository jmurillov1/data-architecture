"""¿El SRI ya publicó un mes? Valida el plazo de frescura: el mes M debe estar disponible el día 20 de M+1.

Uso, desde final-project/:  uv run python -m checks.freshness --year 2026 --month 11
Sale con 0 si el mes está publicado y con 1 si no. Descarga el archivo del año (unos 90 MB) sin guardarlo.
"""
import argparse
import io
import sys
import urllib.request
from datetime import date

URL = 'https://descargas.sri.gob.ec/download/datosAbiertos/sri_recaudacion_{year}.csv'


def rows_of_month(year: int, month: int) -> tuple[int, str]:
    prefix = f'{month:02d} '
    with urllib.request.urlopen(URL.format(year=int(year)), timeout=120) as response:
        modified = response.headers.get('Last-Modified', 'sin fecha')
        lines = io.TextIOWrapper(response, encoding='latin-1')
        month_column = next(lines).rstrip('\r\n').split('|').index('MES')
        count = sum(1 for line in lines if line.split('|')[month_column].startswith(prefix))
    return count, modified


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--year', type=int, required=True)
    parser.add_argument('--month', type=int, choices=range(1, 13), required=True)
    args = parser.parse_args()
    count, modified = rows_of_month(args.year, args.month)
    print(f'Consultado el {date.today():%Y-%m-%d}. Archivo modificado por el SRI: {modified}')
    print(f'Filas de {args.year}-{args.month:02d}: {count}')
    print('PUBLICADO' if count else 'TODAVÍA NO PUBLICADO')
    sys.exit(0 if count else 1)


if __name__ == '__main__':
    main()
