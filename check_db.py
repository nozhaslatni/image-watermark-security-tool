import sqlite3

conn = sqlite3.connect("database/access_control.db")
cursor = conn.cursor()

cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
print("Tables:", cursor.fetchall())

for table in cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    print(f"\nTable '{table[0]}':")
    cursor.execute(f"PRAGMA table_info({table[0]})")
    for col in cursor.fetchall():
        print(f"  {col}")

conn.close()
input("Appuie sur Entrée pour fermer...")