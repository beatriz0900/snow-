from typing import List

KEYWORD_MAP = {
    'supermercado': 'Mercado',
    'mercado': 'Mercado',
    'uber': 'Transporte',
    '99': 'Transporte',
    'ônibus': 'Transporte',
    'restaurante': 'Alimentação',
    'restaurante brasil': 'Alimentação',
    'cinema': 'Lazer',
    'netflix': 'Lazer',
}


def classify_description(desc: str) -> str:
    if not desc:
        return 'Outros'
    s = desc.lower()
    for k, v in KEYWORD_MAP.items():
        if k in s:
            return v
    return 'Outros'


def classify_bulk(descriptions: List[str]) -> List[str]:
    return [classify_description(d) for d in descriptions]


if __name__ == '__main__':
    print(classify_description('Pagamento SUPERMERCADO ABC'))
