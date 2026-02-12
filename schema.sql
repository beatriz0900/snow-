-- Schema for the transactions table used by the app
CREATE TABLE IF NOT EXISTS transactions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  date TEXT,
  description TEXT,
  amount REAL,
  type TEXT,
  category TEXT
);
