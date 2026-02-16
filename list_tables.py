import sqlite3
import os

db_files = [f for f in os.listdir('.') if f.startswith('db.sqlite')]

for db_file in db_files:
    print(f"--- Database: {db_file} ---")
    try:
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print(tables)
        conn.close()
    except Exception as e:
        print(f"Error reading {db_file}: {e}")
