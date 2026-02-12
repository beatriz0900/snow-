# Conectar o banco SQLite (`data.sqlite`) no DBeaver

Siga estes passos para abrir e inspecionar o banco de dados `data.sqlite` do projeto usando o DBeaver:

1. Abra o DBeaver.
2. Menu: Database → New Database Connection.
3. Selecione o driver "SQLite" e clique em Next.
4. Na tela de configuração, aponte o campo "Database file" para o caminho absoluto do arquivo `data.sqlite` do projeto.
   - Exemplo (macOS): /Users/SEU_USUARIO/trizza/snow/data.sqlite
5. Clique em Finish.

Notas úteis:
- Se o arquivo `data.sqlite` ainda não existir, o DBeaver terá a opção de criar um novo banco vazio. O aplicativo cria o DB automaticamente ao rodar `src.app` (chama `init_db`).
- Depois de conectado, expanda a conexão e navegue em "Tables" → `transactions` para ver/editar linhas.
- Use a aba SQL Editor para executar consultas (ex.: `SELECT * FROM transactions ORDER BY date DESC LIMIT 20;`).

Esquema da tabela (ver `schema.sql`):

```sql
-- schema.sql
CREATE TABLE IF NOT EXISTS transactions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  date TEXT,
  description TEXT,
  amount REAL,
  type TEXT,
  category TEXT
);
```

Dicas:
- Se for editar dados manualmente via DBeaver, tome cuidado para não duplicar linhas que também podem ser inseridas pelo endpoint `/load_sample`.
- Para integração com ferramentas externas, exporte resultados em CSV/Excel via DBeaver ou use o endpoint `/export_excel` já disponível no app.
