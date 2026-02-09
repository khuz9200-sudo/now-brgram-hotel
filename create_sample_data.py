"""
Script to create sample data for testing
Run: python manage.py shell < create_sample_data.py
"""
from django.contrib.auth import get_user_model
from core.models import Building, Room, SystemSettings
from guests.models import Guest
from expenses.models import ExpenseCategory
from decimal import Decimal

User = get_user_model()

print("Creating sample data...")

# Create superuser if not exists
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser(
        username='admin',
        email='admin@hotel.com',
        password='admin123',
        role='admin'
    )
    print("✓ Created admin user (username: admin, password: admin123)")

# Create manager user
if not User.objects.filter(username='manager').exists():
    User.objects.create_user(
        username='manager',
        email='manager@hotel.com',
        password='manager123',
        role='manager'
    )
    print("✓ Created manager user (username: manager, password: manager123)")

# Create employee user
if not User.objects.filter(username='employee').exists():
    User.objects.create_user(
        username='employee',
        email='employee@hotel.com',
        password='employee123',
        role='employee'
    )
    print("✓ Created employee user (username: employee, password: employee123)")

# Create system settings
settings = SystemSettings.load()
settings.company_name_ar = 'فندق برجرام'
settings.company_name_en = 'Brgram Hotel'
settings.tax_percentage = Decimal('15.00')
settings.save()
print("✓ Created system settings")

# Create buildings
building1, created = Building.objects.get_or_create(
    code='B1',
    defaults={
        'name_ar': 'المبنى الأول',
        'name_en': 'Building One',
        'address': 'الرياض، المملكة العربية السعودية'
    }
)
if created:
    print("✓ Created Building 1")

building2, created = Building.objects.get_or_create(
    code='B2',
    defaults={
        'name_ar': 'المبنى الثاني',
        'name_en': 'Building Two',
        'address': 'الرياض، المملكة العربية السعودية'
    }
)
if created:
    print("✓ Created Building 2")

# Create rooms for Building 1
room_types = ['single', 'double', 'suite', 'family']
prices = {
    'single': Decimal('200.00'),
    'double': Decimal('300.00'),
    'suite': Decimal('500.00'),
    'family': Decimal('400.00')
}

for floor in range(1, 4):  # 3 floors
    for room_num in range(1, 6):  # 5 rooms per floor
        room_number = f"{floor}0{room_num}"
        room_type = room_types[(floor + room_num) % len(room_types)]
        
        Room.objects.get_or_create(
            building=building1,
            room_number=room_number,
            defaults={
                'room_type': room_type,
                'floor': floor,
                'price_per_day': prices[room_type],
                'status': 'available'
            }
        )

print(f"✓ Created rooms for {building1.name_ar}")

# Create rooms for Building 2
for floor in range(1, 4):  # 3 floors
    for room_num in range(1, 6):  # 5 rooms per floor
        room_number = f"{floor}0{room_num}"
        room_type = room_types[(floor + room_num + 1) % len(room_types)]
        
        Room.objects.get_or_create(
            building=building2,
            room_number=room_number,
            defaults={
                'room_type': room_type,
                'floor': floor,
                'price_per_day': prices[room_type],
                'status': 'available'
            }
        )

print(f"✓ Created rooms for {building2.name_ar}")

# Create expense categories
categories = [
    ('MAINT', 'صيانة', 'Maintenance'),
    ('CLEAN', 'نظافة', 'Cleaning'),
    ('UTIL', 'مرافق', 'Utilities'),
    ('SAL', 'رواتب', 'Salaries'),
    ('SUPP', 'مستلزمات', 'Supplies'),
]

for code, name_ar, name_en in categories:
    ExpenseCategory.objects.get_or_create(
        code=code,
        defaults={
            'name_ar': name_ar,
            'name_en': name_en
        }
    )

print("✓ Created expense categories")

# Create sample guests
sample_guests = [
    {
        'name_ar': 'أحمد محمد',
        'name_en': 'Ahmed Mohammed',
        'phone': '0501234567',
        'id_number': '1234567890',
        'nationality': 'السعودية'
    },
    {
        'name_ar': 'فاطمة علي',
        'name_en': 'Fatima Ali',
        'phone': '0509876543',
        'id_number': '0987654321',
        'nationality': 'السعودية'
    },
]

for guest_data in sample_guests:
    Guest.objects.get_or_create(
        phone=guest_data['phone'],
        defaults=guest_data
    )

print("✓ Created sample guests")

print("\n" + "="*50)
print("Sample data created successfully!")
print("="*50)
print("\nLogin credentials:")
print("Admin: username=admin, password=admin123")
print("Manager: username=manager, password=manager123")
print("Employee: username=employee, password=employee123")
print("\nAccess the system at: http://localhost:8000")

