"""Controles de bronce que necesitan ejecutar la carga. Se escribieron antes que el pipeline.

Interfaz que exigen:
    pipeline.sources.FileSource(path)
    pipeline.bronze.load_month(month, source, lake) -> received, accepted, rejected, written
    pipeline.contracts.ContractError
"""
import importlib
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT / 'data/backup/sri_2025.csv.gz'
FIXTURES = Path(__file__).resolve().parent / 'fixtures'


def _pipeline():
    return tuple(importlib.import_module(f'pipeline.{name}') for name in ('bronze', 'sources', 'contracts'))


def _state(lake: Path):
    from deltalake import DeltaTable

    table = DeltaTable(str(lake / 'bronze/sri_collection'))
    return table.version()


def check_second_load():
    """I3: repetir la carga de un mes no escribe nada."""
    bronze, sources, _ = _pipeline()
    with tempfile.TemporaryDirectory() as tmp:
        lake = Path(tmp)
        first = bronze.load_month(1, sources.FileSource(BACKUP), lake)
        version = _state(lake)
        second = bronze.load_month(1, sources.FileSource(BACKUP), lake)
        obtained = (first.written, second.written, _state(lake) - version, second.accepted - first.accepted)
    return (True, False, 0, 0), obtained


def check_rejected_row():
    """I4: una fila con un valor no numérico termina en rechazadas y el resto entra."""
    bronze, sources, _ = _pipeline()
    with tempfile.TemporaryDirectory() as tmp:
        result = bronze.load_month(1, sources.FileSource(FIXTURES / 'bad_value.csv'), Path(tmp))
    return (4, 3, 1), (result.received, result.accepted, result.rejected)


def check_extra_column():
    """I5: una columna de más detiene el mes y no escribe nada."""
    bronze, sources, contracts = _pipeline()
    with tempfile.TemporaryDirectory() as tmp:
        lake = Path(tmp)
        try:
            bronze.load_month(1, sources.FileSource(FIXTURES / 'extra_column.csv'), lake)
            stopped = False
        except contracts.ContractError:
            stopped = True
        obtained = (stopped, (lake / 'bronze/sri_collection').exists())
    return (True, False), obtained


CHECKS = [
    ('I3', 'la segunda carga no cambia nada', check_second_load),
    ('I4', 'la fila inválida va a rechazadas', check_rejected_row),
    ('I5', 'una columna de más detiene el mes', check_extra_column),
]
