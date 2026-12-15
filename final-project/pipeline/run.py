"""Ejecuta el pipeline.

Uso, desde final-project/:  uv run python -m pipeline.run [--layer bronze] [--month 3] [--lake lake]
"""
import argparse
import time
from pathlib import Path

from pipeline import bronze, sources
from pipeline.config import LAKE


def show(label: str, result: bronze.LoadResult, started: float) -> None:
    print(f'{label:<22} recibidas {result.received:>7}  aceptadas {result.accepted:>7}  '
          f'rechazadas {result.rejected:>3}  {"escrito" if result.written else "sin cambios":<11} '
          f'{time.perf_counter() - started:5.1f} s')


def run_bronze(months: list[int], lake: Path) -> None:
    source = sources.FileSource()
    for month in months:
        started = time.perf_counter()
        show(f'sri mes {month:02d}', bronze.load_month(month, source, lake), started)
    started = time.perf_counter()
    for result in bronze.load_reference(lake):
        show(result.table, result, started)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--layer', choices=['bronze'], default='bronze')
    parser.add_argument('--month', type=int, choices=range(1, 13))
    parser.add_argument('--lake', type=Path, default=LAKE)
    args = parser.parse_args()
    run_bronze([args.month] if args.month else list(range(1, 13)), args.lake)


if __name__ == '__main__':
    main()
