"""
Management command to setup the hotel system with sample data
Usage: python manage.py setup_hotel
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from core.models import Building, Room, SystemSettings
from guests.models import Guest
from expenses.models import ExpenseCategory
from decimal import Decimal

User = get_user_model()


class Command(BaseCommand):
    help = 'Setup hotel system with initial data'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Setting up hotel system...'))

        # Create superuser if not exists
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin',
                email='admin@hotel.com',
                password='admin123',
                role='admin'
            )
            self.stdout.write(self.style.SUCCESS('✓ Created admin user'))

        # Create manager user
        if not User.objects.filter(username='manager').exists():
            User.objects.create_user(
                username='manager',
                email='manager@hotel.com',
                password='manager123',
                role='manager'
            )
            self.stdout.write(self.style.SUCCESS('✓ Created manager user'))

        # Create employee user
        if not User.objects.filter(username='employee').exists():
            User.objects.create_user(
                username='employee',
                email='employee@hotel.com',
                password='employee123',
                role='employee'
            )
            self.stdout.write(self.style.SUCCESS('✓ Created employee user'))

        # Create system settings
        settings = SystemSettings.load()
        settings.company_name_ar = 'فندق برجرام'
        settings.company_name_en = 'Brgram Hotel'
        settings.tax_percentage = Decimal('15.00')
        settings.save()
        self.stdout.write(self.style.SUCCESS('✓ Created system settings'))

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
            self.stdout.write(self.style.SUCCESS('✓ Created Building 1'))

        building2, created = Building.objects.get_or_create(
            code='B2',
            defaults={
                'name_ar': 'المبنى الثاني',
                'name_en': 'Building Two',
                'address': 'الرياض، المملكة العربية السعودية'
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('✓ Created Building 2'))

        # Create rooms
        room_types = ['single', 'double', 'suite', 'family']
        prices = {
            'single': Decimal('200.00'),
            'double': Decimal('300.00'),
            'suite': Decimal('500.00'),
            'family': Decimal('400.00')
        }

        for building in [building1, building2]:
            for floor in range(1, 4):
                for room_num in range(1, 6):
                    room_number = f"{floor}0{room_num}"
                    room_type = room_types[(floor + room_num) % len(room_types)]
                    
                    Room.objects.get_or_create(
                        building=building,
                        room_number=room_number,
                        defaults={
                            'room_type': room_type,
                            'floor': floor,
                            'price_per_day': prices[room_type],
                            'status': 'available'
                        }
                    )
            
            self.stdout.write(self.style.SUCCESS(f'✓ Created rooms for {building.name_ar}'))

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

        self.stdout.write(self.style.SUCCESS('✓ Created expense categories'))

        self.stdout.write(self.style.SUCCESS('\n' + '='*50))
        self.stdout.write(self.style.SUCCESS('Setup completed successfully!'))
        self.stdout.write(self.style.SUCCESS('='*50))
        self.stdout.write(self.style.WARNING('\nLogin credentials:'))
        self.stdout.write(self.style.WARNING('Admin: username=admin, password=admin123'))
        self.stdout.write(self.style.WARNING('Manager: username=manager, password=manager123'))
        self.stdout.write(self.style.WARNING('Employee: username=employee, password=employee123'))

