import os
import tempfile

import pandas as pd

from src.storage import init_db, save_transactions, load_transactions


def test_save_and_load_transactions(tmp_path):
    # create sample dataframe
    df = pd.DataFrame([
        {'date': '2026-02-01', 'description': 'Supermercado X', 'amount': -150.45, 'type': 'debit', 'category': 'Mercado'},
        {'date': '2026-02-02', 'description': 'Uber', 'amount': -23.80, 'type': 'debit', 'category': 'Transporte'},
        {'date': '2026-02-05', 'description': 'Salário', 'amount': 2500.00, 'type': 'credit', 'category': 'Receita'},
    ])

    db_file = tmp_path / 'test_transactions.sqlite'
    db_path = str(db_file)

    # init db and save
    init_db(db_path)
    save_transactions(db_path, df, category_col='category')

    # load and assert
    loaded = load_transactions(db_path)
    assert len(loaded) == 3
    assert 'description' in loaded.columns
    # amounts should match (as floats)
    assert abs(float(loaded.loc[0, 'amount']) - (-150.45)) < 1e-6
import os
import tempfile
import pandas as pd

from src.storage import init_db, save_transactions, load_transactions


def test_save_and_load_transactions():
    # create temp sqlite file
    fd, path = tempfile.mkstemp(suffix='.sqlite')
    os.close(fd)
    try:
        init_db(path)

        df = pd.DataFrame([
            {'date': '2026-02-01', 'description': 'Supermercado ABC', 'amount': -150.45, 'type': 'debit', 'category': 'Mercado'},
            {'date': '2026-02-02', 'description': 'Uber', 'amount': -23.80, 'type': 'debit', 'category': 'Transporte'},
            {'date': '2026-02-05', 'description': 'Salário', 'amount': 2500.00, 'type': 'credit', 'category': 'Renda'},
        ])

        save_transactions(path, df, category_col='category')

        loaded = load_transactions(path)
        assert len(loaded) == 3
        assert set(['date', 'description', 'amount', 'type', 'category']).issubset(set(loaded.columns))
        # check an amount
        amounts = sorted([float(x) for x in loaded['amount']])
        assert round(amounts[0], 2) == -150.45 or round(amounts[0], 2) == -23.80
    finally:
        try:
            os.remove(path)
        except Exception:
            pass
