# Analisador de Gastos (POC)

Pequeno POC que consome um arquivo CSV/Excel de extrato bancário, normaliza transações, categoriza (regras simples) e exibe um dashboard em Streamlit.

Como rodar (macOS / zsh):

1. Criar e ativar um virtualenv (opcional):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Instalar dependências:

```bash
pip install -r requirements.txt
```

3. Rodar a aplicação (Flask):

```bash
# ative o venv e então
python -m src.app
# ou, usando o flask CLI:
FLASK_APP=src.app flask run --host=0.0.0.0 --port=5000
```

4. Testes rápidos:

```bash
pip install pytest
pytest -q
```

Formato de CSV de exemplo (`sample_data/sample.csv`): colunas mínimas "Date,Description,Amount". Datas podem estar em formatos comuns; parser tenta normalizar.

Conteúdo deste POC:

- `src/parser.py` — leitura e normalização do extrato
- `src/classifier.py` — regras simples de categorização
- `src/storage.py` — salvar transações em SQLite (POC)
- `src/app.py` — backend Flask que serve `interfaces/`, aceita uploads e retorna agregações JSON
- `sample_data/sample.csv` — exemplo para testes
- `tests/test_parser.py` — teste mínimo do parser

- `interfaces/` — pasta com HTML/CSS estático para uma interface web (POC). Contém `index.html`, `dashboard.html` e `style.css`.

Notas:
- O sistema usa um classificador baseado em regras por palavra-chave. Podemos adicionar um modelo ML supervisionado em seguida.
- Processamento é local por padrão; tome cuidado com dados sensíveis.
