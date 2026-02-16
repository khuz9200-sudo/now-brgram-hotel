import sqlite3
import os
from datetime import datetime

target_date = "2026-02-15"
tables_to_check = ['reservations_reservation', 'invoices_invoice', 'guests_guest', 'expenses_expense']
db_files = [f for f in os.listdir('.') if f.startswith('db.sqlite') and 'journal' not in f]

print(f"Checking for data created on or after {target_date}...")

for db_file in db_files:
    print(f"\n--- Checking {db_file} ---")
    try:
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        
        # Check if empty
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [t[0] for t in cursor.fetchall()]
        if not tables:
            print("  (Empty database)")
            conn.close()
            continue

        for table in tables_to_check:
            if table not in tables:
                print(f"  {table}: Table not found")
                continue
            
            # Get columns to find date column
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [col[1] for col in cursor.fetchall()]
            
            # Prioritize created_at or similar explicit creation timestamps
            if 'created_at' in columns:
                date_col = 'created_at'
            elif 'date_joined' in columns:
                 date_col = 'date_joined'
            elif 'invoice_date' in columns:
                 date_col = 'invoice_date'
            elif 'check_in' in columns:
                 date_col = 'check_in'
            else:
                 # Fallback
                 date_col = next((c for c in columns if 'date' in c or 'time' in c), None)
            
            if not date_col:
                 print(f"  {table}: No suitable date column found in {columns}")
                 continue

            try:
                # Assuming date format string comparison works (mostly does in sqlite)
                query = f"SELECT COUNT(*) FROM {table} WHERE {date_col} >= '{target_date}'"
                cursor.execute(query)
                count = cursor.fetchone()[0]
                
                if count > 0:
                    print(f"  FOUND {count} records in {table} (using {date_col})")
                    # Show some details (only ID and date)
                    cursor.execute(f"SELECT id, {date_col} FROM {table} WHERE {date_col} >= '{target_date}' LIMIT 3")
                    rows = cursor.fetchall()
                    for row in rows:
                        print(f"    - {row}")
                else:
                    print(f"  {table}: 0 records from today")

            except Exception as e:
                print(f"  Error querying {table}: {e}")

        conn.close()
    except Exception as e:
        print(f"Error reading {db_file}: {e}")
