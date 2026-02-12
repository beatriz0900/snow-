import os
import tempfile

import pandas as pd

from src import app as app_module
from src.storage import init_db, save_transactions


def test_months_and_summary(tmp_path):
    # prepare a temp sqlite db and point app to it
    db_file = tmp_path / 'test_api.sqlite'
    db_path = str(db_file)
    app_module.DB_PATH = db_path
    init_db(db_path)

    # create sample data spanning two months
    df = pd.DataFrame([
        {'date': '2026-01-15', 'description': 'Padaria', 'amount': -20.0, 'type': 'debit', 'category': 'Alimentação'},
        {'date': '2026-01-20', 'description': 'Salário', 'amount': 3000.0, 'type': 'credit', 'category': 'Receita'},
        {'date': '2026-02-05', 'description': 'Cinema', 'amount': -30.0, 'type': 'debit', 'category': 'Lazer'},
        {'date': '2026-02-10', 'description': 'Pet Shop', 'amount': -50.0, 'type': 'debit', 'category': 'Pet'},
        {'date': '2026-02-12', 'description': 'Farmacia', 'amount': -10.0, 'type': 'debit', 'category': 'Saúde'},
    ])

    # save to DB
    save_transactions(db_path, df, category_col='category')

    client = app_module.app.test_client()

    # months endpoint should list both 2026-02 and 2026-01
    r = client.get('/months')
    assert r.status_code == 200
    months = r.get_json()
    assert '2026-02' in months
    assert '2026-01' in months

    # summary for february should return top_categories and recent
    r2 = client.get('/summary?month=2026-02')
    assert r2.status_code == 200
    payload = r2.get_json()
    assert 'income' in payload and 'balance' in payload
    assert 'recent' in payload and isinstance(payload['recent'], list)
    assert 'top_categories' in payload and isinstance(payload['top_categories'], list)

    # top_categories should contain expected categories for feb
    cats = [c.get('category') for c in payload.get('top_categories', [])]
    # at least one of the expected categories present
    assert any(x in cats for x in ('Lazer', 'Pet', 'Saúde'))
