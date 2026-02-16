"""
Clear all data from database (Guests, Reservations, Invoices)
حذف جميع البيانات من قاعدة البيانات
"""
import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hotel_management.settings')
django.setup()

from guests.models import Guest
from reservations.models import Reservation, ReservationEditLog
from invoices.models import Invoice
from expenses.models import Expense

def clear_all_data():
    """Clear all data from the database"""
    
    print("\n" + "="*60)
    print("حذف جميع البيانات من قاعدة البيانات")
    print("Clearing all data from database")
    print("="*60 + "\n")
    
    # Count records before deletion
    invoice_count = Invoice.objects.count()
    reservation_log_count = ReservationEditLog.objects.count()
    reservation_count = Reservation.objects.count()
    guest_count = Guest.objects.count()
    expense_count = Expense.objects.count()
    
    print(f"البيانات الحالية / Current Data:")
    print(f"  - النزلاء / Guests: {guest_count}")
    print(f"  - الحجوزات / Reservations: {reservation_count}")
    print(f"  - الفواتير / Invoices: {invoice_count}")
    print(f"  - المصروفات / Expenses: {expense_count}")
    print(f"  - سجلات تعديل الحجوزات / Reservation Logs: {reservation_log_count}")
    
    total = invoice_count + reservation_count + guest_count + expense_count + reservation_log_count
    
    if total == 0:
        print("\n✓ لا توجد بيانات للحذف")
        print("✓ No data to delete")
        return
    
    print(f"\nالإجمالي / Total: {total} سجل\n")
    
    # Delete in correct order (due to foreign keys)
    print("جاري الحذف / Deleting...")
    
    # 1. Delete Invoices (depends on Reservations)
    if invoice_count > 0:
        Invoice.objects.all().delete()
        print(f"  ✓ تم حذف {invoice_count} فاتورة / Deleted {invoice_count} invoices")
    
    # 2. Delete Reservation Edit Logs (depends on Reservations)
    if reservation_log_count > 0:
        ReservationEditLog.objects.all().delete()
        print(f"  ✓ تم حذف {reservation_log_count} سجل تعديل / Deleted {reservation_log_count} logs")
    
    # 3. Delete Reservations (depends on Guests)
    if reservation_count > 0:
        Reservation.objects.all().delete()
        print(f"  ✓ تم حذف {reservation_count} حجز / Deleted {reservation_count} reservations")
    
    # 4. Delete Guests
    if guest_count > 0:
        Guest.objects.all().delete()
        print(f"  ✓ تم حذف {guest_count} نزيل / Deleted {guest_count} guests")
    
    # 5. Delete Expenses
    if expense_count > 0:
        Expense.objects.all().delete()
        print(f"  ✓ تم حذف {expense_count} مصروف / Deleted {expense_count} expenses")
    
    print("\n" + "="*60)
    print("✓ تم حذف جميع البيانات بنجاح")
    print("✓ All data deleted successfully")
    print("="*60 + "\n")
    
    print("الآن يمكنك استيراد بيانات جديدة:")
    print("Now you can import new data:")
    print("  python import_from_excel.py your_file.xlsx\n")


if __name__ == '__main__':
    clear_all_data()
