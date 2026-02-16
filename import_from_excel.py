"""
Script to import guests and reservations from Excel file
استيراد بيانات النزلاء والحجوزات من ملف Excel
"""
import os
import sys
import django
from datetime import datetime, timedelta
from decimal import Decimal
import pandas as pd

# Setup Django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hotel_management.settings')
django.setup()

from guests.models import Guest
from core.models import Room
from reservations.models import Reservation
from invoices.models import Invoice
from django.utils import timezone
from django.db import transaction


def parse_date(date_value):
    """Parse date from various formats"""
    if pd.isna(date_value) or date_value == '':
        return None
    if isinstance(date_value, datetime):
        return date_value.date()
    if isinstance(date_value, str):
        # Try different date formats
        for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%Y/%m/%d']:
            try:
                return datetime.strptime(date_value, fmt).date()
            except ValueError:
                continue
    return None


def parse_datetime(datetime_value):
    """Parse datetime from various formats"""
    if pd.isna(datetime_value) or datetime_value == '':
        return None
    if isinstance(datetime_value, datetime):
        return timezone.make_aware(datetime_value) if timezone.is_naive(datetime_value) else datetime_value
    if isinstance(datetime_value, str):
        # Try different datetime formats
        for fmt in ['%Y-%m-%d %H:%M:%S', '%d/%m/%Y %H:%M', '%Y-%m-%d %H:%M']:
            try:
                dt = datetime.strptime(datetime_value, fmt)
                return timezone.make_aware(dt)
            except ValueError:
                continue
        # Try date only and add default time (14:00)
        date = parse_date(datetime_value)
        if date:
            dt = datetime.combine(date, datetime.min.time().replace(hour=14))
            return timezone.make_aware(dt)
    return None


def get_or_create_guest(row):
    """Create or get guest from row data"""
    # Required fields
    name_ar = str(row.get('name_ar', row.get('الاسم', ''))).strip()
    phone = str(row.get('phone', row.get('الهاتف', ''))).strip()
    id_number = str(row.get('id_number', row.get('رقم_الهوية', ''))).strip()
    
    if not name_ar or not phone or not id_number:
        raise ValueError(f"Missing required fields: name_ar={name_ar}, phone={phone}, id_number={id_number}")
    
    # Try to find existing guest by ID number or phone
    guest = Guest.objects.filter(id_number=id_number).first()
    if not guest:
        guest = Guest.objects.filter(phone=phone).first()
    
    if guest:
        print(f"  ✓ النزيل موجود: {guest.name_ar}")
        return guest
    
    # Create new guest
    guest_data = {
        'name_ar': name_ar,
        'name_en': row.get('name_en', row.get('الاسم_انجليزي', '')),
        'phone': phone,
        'id_number': id_number,
        'id_type': row.get('id_type', row.get('نوع_الهوية', 'national_id')),
        'gender': row.get('gender', row.get('الجنس', 'male')),
        'nationality': row.get('nationality', row.get('الجنسية', 'Saudi Arabia')),
        'tribe': row.get('tribe', row.get('القبيلة', '')),
        'email': row.get('email', row.get('البريد', '')),
        'address': row.get('address', row.get('العنوان', '')),
    }
    
    # Parse dates
    date_of_birth = parse_date(row.get('date_of_birth', row.get('تاريخ_الميلاد')))
    if date_of_birth:
        guest_data['date_of_birth'] = date_of_birth
    
    id_issue_date = parse_date(row.get('id_issue_date', row.get('تاريخ_اصدار_الهوية')))
    if id_issue_date:
        guest_data['id_issue_date'] = id_issue_date
    
    id_expiry_date = parse_date(row.get('id_expiry_date', row.get('تاريخ_انتهاء_الهوية')))
    if id_expiry_date:
        guest_data['id_expiry_date'] = id_expiry_date
    
    guest = Guest(**guest_data)
    guest.save()
    print(f"  ✓ تم إنشاء نزيل جديد: {guest.name_ar}")
    return guest


def get_room(row):
    """Get room from row data"""
    room_number = str(row.get('room_number', row.get('رقم_الغرفة', ''))).strip()
    
    if not room_number:
        raise ValueError("Missing room_number")
    
    # Find room
    room = Room.objects.filter(room_number=room_number).first()
    if not room:
        raise ValueError(f"Room {room_number} not found")
    
    return room


def create_reservation(guest, room, row):
    """Create reservation from row data"""
    # Parse check-in and check-out
    check_in = parse_datetime(row.get('check_in', row.get('تاريخ_الدخول')))
    if not check_in:
        check_in = timezone.now()
    
    check_out_date = parse_date(row.get('check_out', row.get('تاريخ_الخروج')))
    
    # Booking type
    booking_type = row.get('booking_type', row.get('نوع_الحجز', 'night'))
    
    # Price
    price_per_day = row.get('price_per_day', row.get('السعر_اليومي', room.price_per_day))
    if isinstance(price_per_day, str):
        price_per_day = Decimal(price_per_day.replace(',', ''))
    price_per_day = Decimal(str(price_per_day))
    
    # Number of guests
    number_of_guests = int(row.get('number_of_guests', row.get('عدد_النزلاء', 1)))
    
    # Discount
    discount = row.get('discount', row.get('الخصم', 0))
    if isinstance(discount, str):
        discount = Decimal(discount.replace(',', ''))
    discount = Decimal(str(discount))
    
    # Create reservation
    reservation_data = {
        'guest': guest,
        'room': room,
        'check_in': check_in,
        'check_out': check_out_date,
        'booking_type': booking_type,
        'price_per_day': price_per_day,
        'number_of_guests': number_of_guests,
        'discount': discount,
        'payment_method': row.get('payment_method', row.get('طريقة_الدفع', 'cash')),
    }
    
    # Handle hourly bookings
    if booking_type == 'hourly_5':
        reservation_data['planned_check_out_at'] = check_in + timedelta(hours=5)
    
    reservation = Reservation(**reservation_data)
    reservation.save()
    print(f"  ✓ تم إنشاء حجز: غرفة {room.room_number} - {guest.name_ar}")
    return reservation


def create_invoice(reservation, row):
    """Create invoice from row data"""
    # Get next invoice number
    last_invoice = Invoice.objects.order_by('-id').first()
    if last_invoice:
        try:
            last_num = int(last_invoice.invoice_number.split('-')[-1])
            new_num = last_num + 1
        except:
            new_num = 1
    else:
        new_num = 1
    
    invoice_number = row.get('invoice_number', row.get('رقم_الفاتورة', f'INV-{new_num:06d}'))
    
    # Check if invoice already exists
    if Invoice.objects.filter(invoice_number=invoice_number).exists():
        invoice_number = f'INV-{new_num:06d}'
    
    # Calculate subtotal
    subtotal = reservation.subtotal
    
    # Tax
    tax_percentage = row.get('tax_percentage', row.get('نسبة_الضريبة', 15))
    if isinstance(tax_percentage, str):
        tax_percentage = Decimal(tax_percentage.replace(',', ''))
    tax_percentage = Decimal(str(tax_percentage))
    
    tax_amount = (subtotal * tax_percentage) / 100
    total = subtotal + tax_amount
    
    # Create invoice
    invoice_data = {
        'invoice_number': invoice_number,
        'reservation': reservation,
        'payment_method': reservation.payment_method,
        'invoice_type': row.get('invoice_type', row.get('نوع_الفاتورة', 'daily')),
        'language': row.get('language', row.get('اللغة', 'ar')),
        'invoice_date': parse_date(row.get('invoice_date', row.get('تاريخ_الفاتورة'))) or timezone.now().date(),
        'subtotal': subtotal,
        'tax_amount': tax_amount,
        'total': total,
        'hotel_choice': row.get('hotel_choice', row.get('الفندق', 'hotel1')),
    }
    
    due_date = parse_date(row.get('due_date', row.get('تاريخ_الاستحقاق')))
    if due_date:
        invoice_data['due_date'] = due_date
    
    invoice = Invoice(**invoice_data)
    invoice.save()
    print(f"  ✓ تم إنشاء فاتورة: {invoice_number}")
    return invoice


def import_from_excel(file_path, create_invoices=True, sheet_name=0):
    """
    Import guests and reservations from Excel file
    
    Parameters:
    -----------
    file_path : str
        Path to Excel file
    create_invoices : bool
        Whether to create invoices for reservations (default: True)
    sheet_name : int or str
        Sheet name or index to read (default: 0)
    
    Required columns (Arabic or English names):
    - name_ar / الاسم : Guest name in Arabic (required)
    - phone / الهاتف : Phone number (required)
    - id_number / رقم_الهوية : ID number (required)
    - room_number / رقم_الغرفة : Room number (required)
    
    Optional columns:
    - name_en / الاسم_انجليزي : Guest name in English
    - gender / الجنس : male or female
    - nationality / الجنسية : Nationality
    - id_type / نوع_الهوية : national_id, passport, or residence
    - tribe / القبيلة : Tribe
    - email / البريد : Email
    - address / العنوان : Address
    - date_of_birth / تاريخ_الميلاد : Date of birth
    - id_issue_date / تاريخ_اصدار_الهوية : ID issue date
    - id_expiry_date / تاريخ_انتهاء_الهوية : ID expiry date
    - check_in / تاريخ_الدخول : Check-in date/time
    - check_out / تاريخ_الخروج : Check-out date
    - booking_type / نوع_الحجز : night or hourly_5
    - price_per_day / السعر_اليومي : Price per day
    - number_of_guests / عدد_النزلاء : Number of guests
    - discount / الخصم : Discount amount
    - payment_method / طريقة_الدفع : cash, visa, or bank_transfer
    - invoice_number / رقم_الفاتورة : Invoice number
    - invoice_type / نوع_الفاتورة : daily, monthly, or quotation
    - language / اللغة : ar or en
    - tax_percentage / نسبة_الضريبة : Tax percentage (default: 15)
    """
    print(f"\n{'='*60}")
    print(f"استيراد البيانات من: {file_path}")
    print(f"{'='*60}\n")
    
    # Read Excel file
    try:
        df = pd.read_excel(file_path, sheet_name=sheet_name)
        print(f"✓ تم قراءة الملف: {len(df)} صف\n")
    except Exception as e:
        print(f"✗ خطأ في قراءة الملف: {e}")
        return
    
    # Show column names
    print("الأعمدة الموجودة في الملف:")
    for i, col in enumerate(df.columns, 1):
        print(f"  {i}. {col}")
    print()
    
    success_count = 0
    error_count = 0
    errors = []
    
    # Process each row
    for index, row in df.iterrows():
        try:
            with transaction.atomic():
                print(f"\n[{index + 1}/{len(df)}] معالجة الصف {index + 1}...")
                
                # Create or get guest
                guest = get_or_create_guest(row)
                
                # Get room
                room = get_room(row)
                
                # Create reservation
                reservation = create_reservation(guest, room, row)
                
                # Create invoice if requested
                if create_invoices:
                    invoice = create_invoice(reservation, row)
                
                success_count += 1
                print(f"  ✓ تم بنجاح")
                
        except Exception as e:
            error_count += 1
            error_msg = f"الصف {index + 1}: {str(e)}"
            errors.append(error_msg)
            print(f"  ✗ خطأ: {e}")
    
    # Summary
    print(f"\n{'='*60}")
    print(f"النتائج:")
    print(f"  ✓ نجح: {success_count}")
    print(f"  ✗ فشل: {error_count}")
    print(f"{'='*60}")
    
    if errors:
        print("\nالأخطاء:")
        for error in errors:
            print(f"  - {error}")
    
    print("\nانتهى الاستيراد!")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python import_from_excel.py <excel_file_path> [--no-invoices]")
        print("Example: python import_from_excel.py data.xlsx")
        print("Example: python import_from_excel.py data.xlsx --no-invoices")
        sys.exit(1)
    
    file_path = sys.argv[1]
    create_invoices = '--no-invoices' not in sys.argv
    
    if not os.path.exists(file_path):
        print(f"Error: File not found: {file_path}")
        sys.exit(1)
    
    import_from_excel(file_path, create_invoices=create_invoices)
