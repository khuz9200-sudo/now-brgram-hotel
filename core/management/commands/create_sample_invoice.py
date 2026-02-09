"""
Management command to create sample invoice with all details
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from accounts.models import User
from core.models import Building, Room, SystemSettings
from guests.models import Guest
from reservations.models import Reservation
from invoices.models import Invoice, InvoiceItem


class Command(BaseCommand):
    help = 'Create sample invoice with complete details'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Creating sample invoice...'))
        
        # Update system settings with complete information
        settings = SystemSettings.load()
        settings.company_name_ar = 'فندق برجرام الفاخر'
        settings.company_name_en = 'Brgram Luxury Hotel'
        settings.address_ar = 'شارع الملك فهد، الرياض 12345، المملكة العربية السعودية'
        settings.address_en = 'King Fahd Road, Riyadh 12345, Saudi Arabia'
        settings.phone = '+966 11 234 5678'
        settings.email = 'info@brgramhotel.com'
        settings.tax_number = '300123456789003'
        settings.tax_percentage = Decimal('15.00')
        settings.save()
        
        self.stdout.write(self.style.SUCCESS('✓ System settings updated'))
        
        # Get or create user
        user = User.objects.filter(username='admin').first()
        if not user:
            user = User.objects.create_user(
                username='admin',
                password='admin123',
                role='admin',
                is_staff=True,
                is_superuser=True
            )
        
        # Get or create building
        building = Building.objects.first()
        if not building:
            building = Building.objects.create(
                name_ar='المبنى الأول',
                name_en='Building One',
                address='الرياض'
            )
        
        # Get or create room
        room = Room.objects.first()
        if not room:
            room = Room.objects.create(
                building=building,
                room_number='101',
                room_type='suite',
                floor=1,
                price_per_day=Decimal('500.00'),
                status='available'
            )
        
        # Create guest
        guest = Guest.objects.create(
            name_ar='أحمد محمد العلي',
            name_en='Ahmed Mohammed Al-Ali',
            id_type='national_id',
            id_number='1234567890',
            phone='+966 50 123 4567',
            email='ahmed.ali@example.com',
            nationality='السعودية'
        )
        
        self.stdout.write(self.style.SUCCESS(f'✓ Guest created: {guest.name_ar}'))
        
        # Create reservation
        check_in = timezone.now().date()
        check_out = check_in + timedelta(days=3)
        
        reservation = Reservation.objects.create(
            guest=guest,
            room=room,
            check_in=check_in,
            check_out=check_out,
            price_per_day=room.price_per_day,
            payment_method='cash',
            notes='نزيل مميز - VIP Guest',
            created_by=user
        )
        
        # Reservation is already saved
        
        self.stdout.write(self.style.SUCCESS(f'✓ Reservation created: {reservation.id}'))
        
        # Create invoice (Arabic)
        invoice_ar = Invoice.objects.create(
            reservation=reservation,
            invoice_type='daily',
            language='ar',
            invoice_date=timezone.now().date(),
            status='issued',
            discount=Decimal('100.00'),
            notes='شكراً لاختياركم فندق برجرام الفاخر',
            created_by=user
        )
        
        # Create invoice items
        items_ar = [
            {
                'description_ar': 'إقامة - جناح فاخر (3 ليالي)',
                'description_en': 'Accommodation - Luxury Suite (3 nights)',
                'quantity': 3,
                'unit_price': Decimal('500.00')
            },
            {
                'description_ar': 'خدمة الغرف - إفطار',
                'description_en': 'Room Service - Breakfast',
                'quantity': 3,
                'unit_price': Decimal('75.00')
            },
            {
                'description_ar': 'خدمة الغسيل',
                'description_en': 'Laundry Service',
                'quantity': 1,
                'unit_price': Decimal('50.00')
            },
            {
                'description_ar': 'ميني بار',
                'description_en': 'Mini Bar',
                'quantity': 1,
                'unit_price': Decimal('120.00')
            },
        ]
        
        for item_data in items_ar:
            InvoiceItem.objects.create(
                invoice=invoice_ar,
                **item_data
            )
        
        # Calculate invoice totals
        invoice_ar.calculate_totals()
        invoice_ar.save()
        
        self.stdout.write(self.style.SUCCESS(f'✓ Arabic Invoice created: {invoice_ar.invoice_number}'))
        
        # Create English invoice
        invoice_en = Invoice.objects.create(
            reservation=reservation,
            invoice_type='daily',
            language='en',
            invoice_date=timezone.now().date(),
            status='issued',
            discount=Decimal('100.00'),
            notes='Thank you for choosing Brgram Luxury Hotel',
            created_by=user
        )
        
        # Create invoice items for English invoice
        for item_data in items_ar:
            InvoiceItem.objects.create(
                invoice=invoice_en,
                **item_data
            )
        
        # Calculate invoice totals
        invoice_en.calculate_totals()
        invoice_en.save()
        
        self.stdout.write(self.style.SUCCESS(f'✓ English Invoice created: {invoice_en.invoice_number}'))
        
        # Summary
        self.stdout.write(self.style.SUCCESS('\n' + '='*50))
        self.stdout.write(self.style.SUCCESS('Sample Invoice Created Successfully!'))
        self.stdout.write(self.style.SUCCESS('='*50))
        self.stdout.write(f'Guest: {guest.name_ar}')
        self.stdout.write(f'Room: {room.room_number}')
        self.stdout.write(f'Check-in: {check_in}')
        self.stdout.write(f'Check-out: {check_out}')
        self.stdout.write(f'Arabic Invoice: {invoice_ar.invoice_number}')
        self.stdout.write(f'English Invoice: {invoice_en.invoice_number}')
        self.stdout.write(f'Subtotal: {invoice_ar.subtotal} SAR')
        self.stdout.write(f'Tax: {invoice_ar.tax_amount} SAR')
        self.stdout.write(f'Discount: {invoice_ar.discount} SAR')
        self.stdout.write(f'Total: {invoice_ar.total} SAR')
        self.stdout.write(self.style.SUCCESS('='*50))
        self.stdout.write(self.style.SUCCESS(f'\nView invoices at:'))
        self.stdout.write(f'Arabic: http://localhost:8000/ar/invoices/{invoice_ar.pk}/professional/')
        self.stdout.write(f'English: http://localhost:8000/en/invoices/{invoice_en.pk}/professional/')

