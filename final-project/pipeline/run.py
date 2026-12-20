"""Ejecuta el pipeline.

Uso, desde final-project/:  uv run python -m pipeline.run [--layer bronze|silver|gold] [--month 3] [--lake lake]
Sin --layer ejecuta las tres capas. Repetirlo sin cambios no escribe nada.
"""
import argparse
import time
from pathlib import Path

from pipeline import ai_fragments, bronze, gold, silver, sources
from pipeline.config import LAKE

LAYERS = ('bronze', 'silver', 'gold')


def line(label: str, written: bool, started: float, detail: str = '') -> None:
    print(f'{label:<24} {"escrito" if written else "sin cambios":<11} {time.perf_counter() - started:5.1f} s  {detail}')


def run_bronze(months: list[int], lake: Path) -> None:
    source = sources.FileSource()
    for month in months:
        started = time.perf_counter()
        result = bronze.load_month(month, source, lake)
        line(f'bronze sri {month:02d}', result.written, started,
             f'recibidas {result.received}  aceptadas {result.accepted}  rechazadas {result.rejected}')
    started = time.perf_counter()
    for result in bronze.load_reference(lake):
        line(f'bronze {result.table}', result.written, started,
             f'recibidas {result.received}  aceptadas {result.accepted}  rechazadas {result.rejected}')


def run_silver(months: list[int], lake: Path) -> None:
    for month in months:
        started = time.perf_counter()
        line(f'silver {month:02d}', silver.build(month, lake), started)


def run_gold(months: list[int], lake: Path) -> None:
    started = time.perf_counter()
    dimensions = gold.build_dimensions(lake)
    line('gold dimensiones', bool(dimensions), started, ', '.join(dimensions))
    changed = bool(dimensions)
    for month in months:
        started = time.perf_counter()
        written = gold.build_fact(month, lake)
        changed |= written
        line(f'gold hechos {month:02d}', written, started)
    started = time.perf_counter()
    missing = not (lake / 'gold.duckdb').exists()
    if changed or missing:
        gold.export(lake)
    line('gold.duckdb', changed or missing, started)
    started = time.perf_counter()
    line('gold ai_fragments', ai_fragments.build(lake), started)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--layer', choices=LAYERS)
    parser.add_argument('--month', type=int, choices=range(1, 13))
    parser.add_argument('--lake', type=Path, default=LAKE)
    args = parser.parse_args()
    months = [args.month] if args.month else list(range(1, 13))
    for layer in [args.layer] if args.layer else LAYERS:
        {'bronze': run_bronze, 'silver': run_silver, 'gold': run_gold}[layer](months, args.lake)


if __name__ == '__main__':
    main()
