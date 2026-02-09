from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Building, Room
from guests.models import Guest
from reservations.models import Reservation
from invoices.models import Invoice, InvoiceItem


class CheckoutUnpaidReminderTests(TestCase):
	def setUp(self):
		User = get_user_model()
		self.user = User.objects.create_user(username='u1', password='pass1234')
		# Some projects use role/permissions on the user; keep it consistent if present.
		if hasattr(self.user, 'role'):
			self.user.role = 'admin'
			self.user.save()
		self.client.login(username='u1', password='pass1234')

		self.building = Building.objects.create(name_ar='مبنى', name_en='Building', code='TB')
		self.room = Room.objects.create(
			building=self.building,
			room_number='101',
			room_type='single',
			floor=1,
			price_per_day=Decimal('10.00'),
			status='occupied',
		)
		self.guest = Guest.objects.create(name_ar='نزيل', name_en='Guest', phone='123')
		self.reservation = Reservation.objects.create(
			guest=self.guest,
			room=self.room,
			check_in=timezone.now() - timezone.timedelta(days=1),
			check_out=timezone.localdate(),
			price_per_day=Decimal('10.00'),
			payment_method='cash',
			created_by=self.user,
		)

		# Create an unpaid invoice with an item so it has a total
		inv = Invoice.objects.create(
			invoice_number='',
			reservation=self.reservation,
			payment_method=Invoice.PAYMENT_METHOD_UNPAID,
			invoice_type='daily',
			language='ar',
			hotel_choice='hotel1',
			invoice_date=timezone.localdate(),
		)
		InvoiceItem.objects.create(
			invoice=inv,
			description_ar='بند',
			description_en='Item',
			quantity=1,
			unit_price=Decimal('5.00'),
		)
		inv.calculate_totals()
		inv.save(update_fields=['subtotal', 'tax_amount', 'total'])

	def test_checkout_shows_confirmation_when_unpaid(self):
		url = reverse('core:checkout', kwargs={'reservation_id': self.reservation.pk})
		resp = self.client.get(url)
		self.assertEqual(resp.status_code, 200)
		self.assertTemplateUsed(resp, 'core/checkout_confirm.html')
		self.assertContains(resp, 'غير مسددة')

	def test_checkout_post_completes_checkout(self):
		url = reverse('core:checkout', kwargs={'reservation_id': self.reservation.pk})
		resp = self.client.post(url, data={'next': reverse('core:dashboard')})
		self.assertEqual(resp.status_code, 302)
		self.assertIn('/auto-print/', resp['Location'])

		self.room.refresh_from_db()
		self.reservation.refresh_from_db()
		self.assertEqual(self.room.status, 'cleaning')
		self.assertIsNotNone(self.reservation.actual_check_out)