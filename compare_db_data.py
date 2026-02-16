
import sqlite3
import os
import datetime

db_path = 'db.sqlite3.migrated_to_mysql'

if not os.path.exists(db_path):
    print(f"Error: {db_path} not found.")
else:
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print(f"--- Analyzing {db_path} ---")
        
        # Check Guests
        try:
            # Inspection of columns to avoid errors
            cursor.execute("PRAGMA table_info(guests_guest)")
            cols = [info[1] for info in cursor.fetchall()]
            name_col = 'full_name' if 'full_name' in cols else 'name_en'  # Guessing
            if 'name' in cols: name_col = 'name'
            
            cursor.execute(f"SELECT id, {name_col}, created_at, updated_at FROM guests_guest ORDER BY updated_at DESC LIMIT 5")
            print(f"\nRecent Guests (using {name_col}):")
            for row in cursor.fetchall():
                print(row)
        except Exception as e:
            print(f"Guest Error: {e}")

        # Check Reservations/Rooms if possible (guess table names)
        # Usually checking 'django_migrations' helps too
        
        # Check Reservations
        try:
            cursor.execute("SELECT id, check_in, created_at, updated_at FROM reservations_reservation ORDER BY updated_at DESC LIMIT 5")
            print("\nRecent Reservations:")
            for row in cursor.fetchall():
                print(row)
        except Exception as e:
            print(f"Reservation Error: {e}")

        conn.close()

    except Exception as e:
        print(f"Connection Error: {e}")

# Also check MySQL
import django
from django.conf import settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hotel_management.settings')
try:
    django.setup()
    from guests.models import Guest
    from reservations.models import Reservation
    
    print("\n--- Analyzing MySQL (Current Active) ---")
    print("Recent Guests:")
    for g in Guest.objects.order_by('-updated_at')[:5]:
        # Using getattr to be safe, defaulting to name_en or full_name
        name_val = getattr(g, 'full_name', getattr(g, 'name_en', getattr(g, 'name', 'Unknown')))
        print(f"{g.id}, {name_val}, {g.created_at}, {g.updated_at}")
        
    print("\nRecent Reservations:")
    for r in Reservation.objects.order_by('-updated_at')[:5]:
        print(f"{r.id}, {r.check_in}, {r.created_at}, {r.updated_at}")
        
except Exception as e:
    print(f"MySQL Error: {e}")
