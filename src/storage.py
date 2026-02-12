import sqlite3
from typing import Iterable

import pandas as pd


def init_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(
        '''
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT,
        description TEXT,
        amount REAL,
        type TEXT,
        category TEXT
    )
    '''
    )
    conn.commit()
    conn.close()


def save_transactions(path: str, df: pd.DataFrame, category_col: str = 'category'):
    conn = sqlite3.connect(path)
    df_to_save = df.copy()
    if category_col not in df_to_save.columns:
        df_to_save[category_col] = None
    df_to_save[['date', 'description', 'amount', 'type', category_col]].to_sql('transactions', conn, if_exists='append', index=False)
    conn.close()


def load_transactions(path: str) -> pd.DataFrame:
    conn = sqlite3.connect(path)
    df = pd.read_sql_query('SELECT * FROM transactions', conn)
    conn.close()
    return df


def insert_transaction(path: str, date: str, description: str, amount: float, type_: str = None, category: str = None) -> int:
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(
        'INSERT INTO transactions (date, description, amount, type, category) VALUES (?, ?, ?, ?, ?)',
        (date, description, amount, type_, category),
    )
    conn.commit()
    rowid = cur.lastrowid
    conn.close()
    return rowid


def update_transaction(path: str, trans_id: int, **fields) -> int:
    if not fields:
        return 0
    allowed = {'date', 'description', 'amount', 'type', 'category'}
    set_parts = []
    values = []
    for k, v in fields.items():
        if k in allowed:
            set_parts.append(f"{k} = ?")
            values.append(v)
    if not set_parts:
        return 0
    values.append(trans_id)
    sql = f"UPDATE transactions SET {', '.join(set_parts)} WHERE id = ?"
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(sql, values)
    conn.commit()
    affected = cur.rowcount
    conn.close()
    return affected


def delete_transaction(path: str, trans_id: int) -> int:
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute('DELETE FROM transactions WHERE id = ?', (trans_id,))
    conn.commit()
    affected = cur.rowcount
    conn.close()
    return affected
