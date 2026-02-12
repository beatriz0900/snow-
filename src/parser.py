import io
from typing import Tuple

import pandas as pd


def read_file(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """Detecta CSV ou Excel e lê em um DataFrame bruto."""
    # try excel first by extension
    lower = filename.lower()
    if lower.endswith(('.xls', '.xlsx')):
        return pd.read_excel(io.BytesIO(file_bytes))

    # otherwise assume csv — try different encodings and separators
    text = file_bytes.decode('utf-8', errors='ignore')
    # pandas can often infer separator
    try:
        return pd.read_csv(io.StringIO(text))
    except Exception:
        # fallback: try semicolon
        return pd.read_csv(io.StringIO(text), sep=';')


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza colunas para: date, description, amount."""
    df = df.copy()

    # Map common column names
    cols = {c.lower(): c for c in df.columns}

    def find_col(names):
        for n in names:
            if n in cols:
                return cols[n]
        return None

    date_col = find_col(['date', 'data', 'transaction date', 'dt'])
    desc_col = find_col(['description', 'descricao', 'detalhes', 'historico', 'history'])
    amt_col = find_col(['amount', 'valor', 'amount (brl)', 'valor (r$)', 'value'])

    if date_col is None or desc_col is None or amt_col is None:
        # try heuristics: pick first datetime-like column for date
        for c in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[c]):
                date_col = date_col or c
            if df[c].dtype == object and df[c].astype(str).str.len().mean() > 5:
                desc_col = desc_col or c
        # amount: numeric column
        for c in df.columns:
            if pd.api.types.is_numeric_dtype(df[c]):
                amt_col = amt_col or c

    if date_col is None or desc_col is None or amt_col is None:
        raise ValueError('Não foi possível encontrar colunas mínimas (data, descrição, valor)')

    out = pd.DataFrame()
    out['date'] = pd.to_datetime(df[date_col], dayfirst=True, errors='coerce')
    out['description'] = df[desc_col].astype(str).str.strip()

    # Normalize amount: remove thousands sep, replace comma as decimal if needed
    def parse_amount(x):
        if pd.isna(x):
            return None
        s = str(x).strip()
        # handle formats like 1.234,56 or 1,234.56
        if s.count(',') > 0 and s.count('.') > 0:
            if s.find(',') > s.find('.'):
                s = s.replace('.', '').replace(',', '.')
            else:
                s = s.replace(',', '')
        else:
            s = s.replace(',', '.')
        try:
            return float(s)
        except Exception:
            return None

    out['amount'] = df[amt_col].apply(parse_amount)

    # Determine type
    out['type'] = out['amount'].apply(lambda x: 'credit' if x and x > 0 else 'debit')

    # drop rows without date or amount
    out = out.dropna(subset=['date', 'amount'])

    # reorder
    out = out[['date', 'description', 'amount', 'type']]
    out = out.reset_index(drop=True)
    return out


if __name__ == '__main__':
    # small manual test
    sample = 'Date,Description,Amount\n2026-02-01,Supermercado XYZ,-150.45\n2026-02-02,Uber,-23.80\n'
    df = read_file(sample.encode('utf-8'), 'sample.csv')
    print(normalize(df))
