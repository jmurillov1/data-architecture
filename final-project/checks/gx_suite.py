"""Suite de Great Expectations sobre plata. Sale con 1 si alguna expectativa falla.

Uso, desde final-project/:  uv run python -m checks.gx_suite [--bad-batch]
El lote roto (checks/fixtures/bad_batch.csv) debe fallar por cuatro razones: un nulo, un monto
negativo, un código de cantón inexistente y un duplicado.
"""
import argparse
import os
import sys
from pathlib import Path

os.environ['GX_ANALYTICS_ENABLED'] = 'false'  # sin telemetría; antes de importar

import great_expectations as gx  # noqa: E402
import great_expectations.expectations as gxe  # noqa: E402

from pipeline import delta  # noqa: E402
from pipeline.config import LAKE, ROOT  # noqa: E402

# Silver conserva provincia y cantón reportados: con ellos el grano es el de la fuente.
GRAIN = ['year', 'month', 'reported_province', 'reported_canton', 'tax_name', 'taxpayer_type',
         'large_taxpayer', 'activity_code']
COLUMNS = ', '.join([*GRAIN, 'canton_code', 'CAST(amount AS DOUBLE) AS amount'])
BAD_BATCH = ROOT / 'checks/fixtures/bad_batch.csv'


def expectations(canton_codes: list[str]) -> list:
    return [
        *[gxe.ExpectColumnValuesToNotBeNull(column=c) for c in [*GRAIN, 'amount']],
        gxe.ExpectColumnValuesToBeBetween(column='amount', min_value=0),
        gxe.ExpectColumnValuesToBeBetween(column='month', min_value=1, max_value=12),
        gxe.ExpectColumnValuesToBeInSet(column='large_taxpayer', value_set=['NO', 'S', 'G', 'Q']),
        gxe.ExpectColumnValuesToBeInSet(column='taxpayer_type',
                                        value_set=['PERSONAS NATURALES', 'SOCIEDADES', 'NO TIENE']),
        gxe.ExpectColumnValuesToBeInSet(column='canton_code', value_set=canton_codes),
        gxe.ExpectCompoundColumnsToBeUnique(column_list=GRAIN),
    ]


def validate(frame, canton_codes: list[str]):
    context = gx.get_context(mode='ephemeral')
    context.variables.progress_bars = {'globally': False}
    batches = context.data_sources.add_pandas('memory').add_dataframe_asset('silver')
    batch = batches.add_batch_definition_whole_dataframe('all').get_batch(batch_parameters={'dataframe': frame})
    suite = gx.ExpectationSuite(name='silver', expectations=expectations(canton_codes))
    return batch.validate(suite)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--bad-batch', action='store_true')
    args = parser.parse_args()
    con = delta.connect()
    codes = [r[0] for r in con.execute('SELECT DPA_CANTON FROM delta_scan(?)',
                                       [str(LAKE / 'bronze/dpa_canton')]).fetchall()] + ['0000']
    if args.bad_batch:
        query = f"SELECT {COLUMNS} FROM read_csv(?, header=true, types={{'activity_code': 'VARCHAR', " \
                "'canton_code': 'VARCHAR', 'large_taxpayer': 'VARCHAR'})"
        frame = con.execute(query, [str(BAD_BATCH)]).df()
    else:
        frame = con.execute(f'SELECT {COLUMNS} FROM delta_scan(?)', [str(LAKE / 'silver/collection')]).df()

    result = validate(frame, codes)
    print(f"Great Expectations {gx.__version__} · {'lote roto' if args.bad_batch else 'plata'} · {len(frame)} filas")
    for item in result.results:
        config = item.expectation_config
        target = config.kwargs.get('column') or 'grano'
        print(f"{'OK   ' if item.success else 'FALLA'} {config.type:<42} {target:<18} "
              f"filas que incumplen: {item.result.get('unexpected_count', 0)}")
    passed = sum(item.success for item in result.results)
    print(f'\n{passed} de {len(result.results)} expectativas cumplidas')
    sys.exit(0 if result.success else 1)


if __name__ == '__main__':
    main()
