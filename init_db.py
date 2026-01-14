import sqlite3

conn = sqlite3.connect("sample.db")

conn.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    jan TEXT,
    price TEXT,
    last_updated TEXT
)
""")

conn.execute("""
INSERT INTO products (name, jan)
VALUES ('テスト商品', '4900000000000')
""")

conn.commit()
conn.close()

print("DB 初期化完了")
