from decimal import Decimal
from datetime import datetime, timedelta, time
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model

from core.models import Building, Room
from guests.models import Guest
from invoices.models import Invoice, InvoiceItem
from .forms import ReservationForm
from .models import Reservation


class ReservationRenewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='admin1', password='pass1234')
        self.user.role = 'admin'
        self.user.language_preference = 'ar'
        self.user.save()

        self.client.login(username='admin1', password='pass1234')

        self.building = Building.objects.create(name_ar='مبنى', name_en='Building', code='B1')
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
            name_en='Guest',
            phone='99999999',
            id_type='national_id',
            id_number='ID1',
            nationality='omani',
        )
        self.reservation = Reservation.objects.create(
            guest=self.guest,
            room=self.room,
            check_in=timezone.now(),
            check_out=timezone.localdate() + timedelta(days=1),
            price_per_day=Decimal('10.00'),
            payment_method='cash',
            created_by=self.user,
        )

        # Existing invoice (hotel2) so renew uses same hotel choice
        self.existing_invoice = Invoice.objects.create(
            invoice_number='',
            reservation=self.reservation,
            invoice_type='daily',
            language='ar',
            hotel_choice='hotel2',
            invoice_date=timezone.localdate(),
        )

    def test_room_get_active_reservation_uses_actual_checkout(self):
        self.assertEqual(self.room.get_active_reservation().pk, self.reservation.pk)

        # Planned checkout can be set and it should still be active
        self.reservation.check_out = timezone.localdate() + timedelta(days=10)
        self.reservation.save()
        self.assertEqual(self.room.get_active_reservation().pk, self.reservation.pk)

        # Actual checkout ends activity
        self.reservation.actual_check_out = timezone.now()
        self.reservation.save()
        self.assertIsNone(self.room.get_active_reservation())

    def test_renew_creates_new_invoice_and_extends_checkout(self):
        old_check_out = self.reservation.check_out

        url = reverse('reservations:renew', kwargs={'pk': self.reservation.pk})
        resp = self.client.post(url, data={
            'days': 2,
            'paid_now': 'yes',
            'payment_method': 'cash',
            'next': reverse('core:dashboard'),
        })
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/auto-print/', resp['Location'])

        self.reservation.refresh_from_db()
        self.assertEqual(self.reservation.check_out, old_check_out + timedelta(days=2))

        latest_invoice = self.reservation.invoices.order_by('-created_at').first()
        self.assertIsNotNone(latest_invoice)
        self.assertEqual(latest_invoice.invoice_date, timezone.localdate())
        self.assertEqual(latest_invoice.hotel_choice, 'hotel2')
        self.assertEqual(latest_invoice.payment_method, 'cash')

        item = latest_invoice.items.first()
        self.assertIsNotNone(item)
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.unit_price, Decimal('10.00'))

    def test_renew_unpaid_creates_invoice_unpaid(self):
        url = reverse('reservations:renew', kwargs={'pk': self.reservation.pk})
        resp = self.client.post(url, data={
            'days': 1,
            'paid_now': 'no',
            'next': reverse('core:dashboard'),
        })
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/auto-print/', resp['Location'])

        invoice = self.reservation.invoices.order_by('-created_at').first()
        self.assertIsNotNone(invoice)
        self.assertEqual(invoice.payment_method, 'unpaid')

    def test_renew_blocked_when_checked_out(self):
        self.reservation.actual_check_out = timezone.now()
        self.reservation.save()

        url = reverse('reservations:renew', kwargs={'pk': self.reservation.pk})
        resp = self.client.post(url, data={'days': 1})
        self.assertEqual(resp.status_code, 302)


class ReservationFormEarlyMorningCheckoutChoiceTests(TestCase):
    def setUp(self):
        self.building = Building.objects.create(name_ar='مبنى', name_en='Building', code='B2')
        self.room = Room.objects.create(
            building=self.building,
            room_number='201',
            room_type='single',
            floor=2,
            price_per_day=Decimal('10.00'),
            status='available',
        )

    def _base_form_data(self, check_in_dt, **overrides):
        data = {
            'guest_phone': '99999999',
            'room': str(self.room.pk),
            'check_in': check_in_dt,
            'check_out': '',
            'number_of_guests': '1',
            'price_per_day': '10.00',
            'payment_method': 'cash',
            'notes': '',
        }
        data.update(overrides)
        return data

    def test_early_morning_requires_choice_when_checkout_missing(self):
        check_in = timezone.make_aware(datetime(2026, 2, 7, 2, 0, 0))
        form = ReservationForm(data=self._base_form_data(check_in))
        self.assertFalse(form.is_valid())
        self.assertIn('early_morning_checkout_choice', form.errors)

    def test_early_morning_same_day_sets_checkout_date(self):
        check_in = timezone.make_aware(datetime(2026, 2, 7, 2, 0, 0))
        form = ReservationForm(data=self._base_form_data(
            check_in,
            early_morning_checkout_choice='same_day',
        ))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['check_out'], check_in.date())

    def test_early_morning_next_day_sets_checkout_date(self):
        check_in = timezone.make_aware(datetime(2026, 2, 7, 2, 0, 0))
        form = ReservationForm(data=self._base_form_data(
            check_in,
            early_morning_checkout_choice='next_day',
        ))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['check_out'], check_in.date() + timedelta(days=1))

    def test_non_early_morning_does_not_require_choice(self):
        check_in = timezone.make_aware(datetime(2026, 2, 7, 7, 0, 0))
        form = ReservationForm(data=self._base_form_data(check_in))
        self.assertTrue(form.is_valid(), form.errors)


class ReservationLateChargeTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='admin2', password='pass1234')
        self.user.role = 'admin'
        self.user.language_preference = 'ar'
        self.user.save()

        self.client.login(username='admin2', password='pass1234')

        self.building = Building.objects.create(name_ar='مبنى', name_en='Building', code='B3')
        self.room = Room.objects.create(
            building=self.building,
            room_number='301',
            room_type='single',
            floor=3,
            price_per_day=Decimal('100.00'),
            status='occupied',
        )
        self.guest = Guest.objects.create(
            name_ar='ضيف',
            name_en='Guest',
            phone='88888888',
            id_type='national_id',
            id_number='ID2',
            nationality='omani',
        )

        self.today = timezone.localdate()
        self.after_3pm = timezone.make_aware(datetime.combine(self.today, time(16, 0, 0)))
        self.before_3pm = timezone.make_aware(datetime.combine(self.today, time(14, 0, 0)))

        self.reservation = Reservation.objects.create(
            guest=self.guest,
            room=self.room,
            check_in=self.after_3pm - timedelta(hours=6),
            check_out=self.today,
            price_per_day=Decimal('100.00'),
            payment_method='cash',
            created_by=self.user,
        )

    @patch('django.utils.timezone.now')
    def test_late_charge_half_day_creates_invoice_and_item(self, mocked_now):
        mocked_now.return_value = self.after_3pm

        url = reverse('reservations:late_charge', kwargs={'pk': self.reservation.pk})
        resp = self.client.post(url, data={
            'charge_type': 'half_day',
            'payment_method': 'visa',
            'next': reverse('core:dashboard'),
        })
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/auto-print/', resp['Location'])

        invoice = self.reservation.invoices.order_by('-created_at').first()
        self.assertIsNotNone(invoice)
        self.assertEqual(invoice.invoice_date, self.today)
        self.assertEqual(invoice.payment_method, 'visa')

        item = invoice.items.first()
        self.assertIsNotNone(item)
        self.assertEqual(item.description_en, 'Late checkout')
        self.assertEqual(item.quantity, 1)
        self.assertEqual(item.unit_price, Decimal('50.00'))

    @patch('django.utils.timezone.now')
    def test_late_charge_prevents_duplicate_for_same_day(self, mocked_now):
        mocked_now.return_value = self.after_3pm

        url = reverse('reservations:late_charge', kwargs={'pk': self.reservation.pk})
        self.client.post(url, data={
            'charge_type': 'half_day',
            'payment_method': 'cash',
        })
        first_invoice = self.reservation.invoices.order_by('-created_at').first()
        self.assertIsNotNone(first_invoice)

        resp2 = self.client.post(url, data={
            'charge_type': 'full_day',
            'payment_method': 'visa',
        })
        self.assertEqual(resp2.status_code, 302)
        self.assertIn(f"/invoices/{first_invoice.pk}/auto-print/", resp2['Location'])

        self.assertEqual(
            InvoiceItem.objects.filter(
                invoice__reservation=self.reservation,
                invoice__invoice_date=self.today,
                description_en='Late checkout',
            ).count(),
            1,
        )

    @patch('django.utils.timezone.now')
    def test_late_charge_blocked_before_3pm(self, mocked_now):
        mocked_now.return_value = self.before_3pm

        url = reverse('reservations:late_charge', kwargs={'pk': self.reservation.pk})
        resp = self.client.post(url, data={
            'charge_type': 'half_day',
            'payment_method': 'cash',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('core:dashboard'), resp['Location'])
        self.assertEqual(self.reservation.invoices.count(), 0)
