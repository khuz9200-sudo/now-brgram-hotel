from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Building, Room
from guests.models import Guest
from reservations.models import Reservation

from .models import Invoice, InvoiceEditLog


class InvoiceSettleTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.superuser = User.objects.create_superuser(
            username='admin_settle',
            email='admin_settle@example.com',
            password='pass12345',
            role='admin',
        )
        self.manager = User.objects.create_user(
            username='mgr_settle',
            email='mgr_settle@example.com',
            password='pass12345',
            role='manager',
        )
        self.employee = User.objects.create_user(
            username='emp_settle',
            email='emp_settle@example.com',
            password='pass12345',
            role='employee',
        )

        self.building = Building.objects.create(name_ar='مبنى', name_en='Building', code='TS')
        self.room = Room.objects.create(
            building=self.building,
            room_number='101',
            room_type='single',
            floor=1,
            price_per_day=Decimal('10.00'),
            status='occupied',
        )
        self.guest = Guest.objects.create(
            name_ar='ضيف',
            phone='99999999',
            id_number='ID-TEST-1',
        )
        self.reservation = Reservation.objects.create(
            guest=self.guest,
            room=self.room,
            check_in=timezone.now(),
            check_out=timezone.localdate(),
            price_per_day=Decimal('10.00'),
            number_of_guests=1,
        )
        self.invoice = Invoice.objects.create(
            invoice_number='INV-TEST-0001',
            reservation=self.reservation,
            payment_method=Invoice.PAYMENT_METHOD_UNPAID,
            invoice_date=timezone.localdate(),
            subtotal=Decimal('50.00'),
            tax_amount=Decimal('0.00'),
            total=Decimal('50.00'),
            created_by=self.superuser,
        )

    def test_employee_without_permission_cannot_access(self):
        self.client.login(username='emp_settle', password='pass12345')
        url = reverse('invoices:settle', args=[self.invoice.pk])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('core:dashboard'), resp['Location'])

    def test_manager_not_superuser_is_blocked(self):
        # Manager has manage_invoices permission, but is not superuser.
        self.client.login(username='mgr_settle', password='pass12345')
        url = reverse('invoices:settle', args=[self.invoice.pk])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('invoices:detail', args=[self.invoice.pk]), resp['Location'])

    def test_superuser_can_settle_unpaid_invoice(self):
        self.client.login(username='admin_settle', password='pass12345')
        url = reverse('invoices:settle', args=[self.invoice.pk])

        get_resp = self.client.get(url)
        self.assertEqual(get_resp.status_code, 200)

        next_url = reverse('core:dashboard')
        post_resp = self.client.post(url, {'payment_method': 'cash', 'next': next_url})
        self.assertEqual(post_resp.status_code, 302)
        self.assertEqual(post_resp['Location'], next_url)

        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.payment_method, 'cash')
        self.assertEqual(self.invoice.invoice_date, timezone.localdate())
        self.assertEqual(self.invoice.modified_by_id, self.superuser.id)

        self.assertTrue(
            InvoiceEditLog.objects.filter(invoice=self.invoice, edited_by=self.superuser).exists()
        )

        log = InvoiceEditLog.objects.filter(invoice=self.invoice, edited_by=self.superuser).first()
        self.assertIsNotNone(log)
        self.assertTrue((log.note or '').startswith('[SETTLED_FROM_UNPAID]'))

    def test_superuser_cannot_settle_with_unpaid_method(self):
        self.client.login(username='admin_settle', password='pass12345')
        url = reverse('invoices:settle', args=[self.invoice.pk])

        resp = self.client.post(url, {'payment_method': 'unpaid'})
        self.assertEqual(resp.status_code, 200)

        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.payment_method, Invoice.PAYMENT_METHOD_UNPAID)
        self.assertEqual(InvoiceEditLog.objects.count(), 0)

