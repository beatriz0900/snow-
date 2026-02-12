import os
from src.parser import read_file, normalize


def test_sample_parser():
    path = os.path.join(os.path.dirname(__file__), '..', 'sample_data', 'sample.csv')
    path = os.path.abspath(path)
    with open(path, 'rb') as f:
        raw = read_file(f.read(), 'sample.csv')
    df = normalize(raw)
    assert 'date' in df.columns
    assert 'description' in df.columns
    assert 'amount' in df.columns
    assert len(df) >= 3
