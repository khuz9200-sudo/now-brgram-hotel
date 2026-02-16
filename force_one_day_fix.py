import os
import sys
import django
from datetime import timedelta

sys.path.append(os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hotel_management.settings')
django.setup()

from reservations.models import Reservation
from invoices.models import InvoiceItem

def force_fix():
    print("Fixing night reservations to be exactly 1 night...")
    
    # Filter only night bookings
    reservations = Reservation.objects.filter(booking_type='night')
    
    count = 0
    fixed = 0
    
    for res in reservations:
        count += 1
        
        # Force 1 day duration
        new_checkout = res.check_in.date() + timedelta(days=1)
        
        # Check if it needs update (different date OR check if invoice item quantity is wrong)
        needs_update = False
        if res.check_out != new_checkout:
            res.check_out = new_checkout
            res.save()
            needs_update = True
            fixed += 1
            
        # Also check invoice items specifically
        for invoice in res.invoices.all():
            recalc = False
            for item in invoice.items.all():
                if item.quantity != 1:
                    item.quantity = 1
                    item.total = item.unit_price * 1
                    item.description_ar = f"إقامة - 1 ليلة (غرفة {res.room.room_number})"
                    item.description_en = f"Accommodation - 1 Night(s) (Room {res.room.room_number})"
                    item.save()
                    recalc = True
                    needs_update = True # Mark as updated if we fixed the item
            
            if recalc:
                invoice.calculate_totals()
                invoice.save()
        
        if count % 1000 == 0:
            print(f"Checked {count}...")

    print(f"Done. Checked {count}. Fixed/Updated {fixed} records.")

if __name__ == '__main__':
    force_fix()
