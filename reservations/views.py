"""
Views for reservations app
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.urls import reverse
from django.utils.translation import gettext as _
from django.conf import settings
from django.http import JsonResponse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils import timezone
from django.db import transaction
from django.core.paginator import Paginator
from .models import Reservation, ReservationEditLog
from django.db.models import Prefetch, Exists, OuterRef, Subquery
from invoices.models import Invoice, InvoiceEditLog
from .forms import ReservationForm, ReservationRenewForm, ReservationLateChargeForm
from guests.models import Guest
from urllib.parse import urlencode
import os
import re
import mimetypes
import base64
import threading
from io import BytesIO
import hashlib
from datetime import datetime, date, timedelta


def _get_invoice_language_from_user(request):

    """Return invoice language ('ar'/'en') based on user preference with safe fallback."""

    language = (getattr(request.user, 'language_preference', None) or 'ar').lower()
    if language not in {'ar', 'en'}:
        language = 'ar'
    return language


# Access/ODBC (MDB) reads can fail intermittently if multiple requests hit the file at once.
# Serialize scanner MDB reads to avoid lock/contention when front/back are fetched together.
_SCAN_MDB_LOCK = threading.Lock()


def _get_safe_next_url(request, default=None):
    """Return a safe next URL from GET/POST or a default.

    Prevents open redirects by allowing only same-host (or relative) URLs.
    """
    raw_next = (request.POST.get('next') or request.GET.get('next') or '').strip()
    if raw_next and url_has_allowed_host_and_scheme(
        raw_next,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return raw_next
    return default


@login_required
def reservations_list(request):
    """
    List all reservations
    """
    if not request.user.check_permission('view_reservation'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    payment_method = request.GET.get('payment_method', '')

    settle_token = '[SETTLED_FROM_UNPAID]'
    settled_from_unpaid_exists = InvoiceEditLog.objects.filter(
        invoice_id=OuterRef('pk'),
        note__startswith=settle_token,
    )

    invoice_qs = (
        Invoice.objects.annotate(settled_from_unpaid=Exists(settled_from_unpaid_exists))
        .prefetch_related('edit_logs')
        .order_by('-invoice_date', '-created_at')
    )

    reservations = Reservation.objects.select_related(
        'guest', 'room', 'created_by'
    ).prefetch_related(
        'edit_logs',
        Prefetch('invoices', queryset=invoice_qs)
    ).all()


    # Flag reservations that have any unpaid invoices (used for red row highlight).
    unpaid_exists = Invoice.objects.filter(
        reservation_id=OuterRef('pk'),
        payment_method=Invoice.PAYMENT_METHOD_UNPAID,
    )

    # Also attach an unpaid invoice id for *today* only (used to show the "Pay" button
    # next to "Unpaid" in tables).
    today = timezone.localdate()
    unpaid_today_invoice_id = Subquery(
        Invoice.objects.filter(
            reservation_id=OuterRef('pk'),
            payment_method=Invoice.PAYMENT_METHOD_UNPAID,
            invoice_date=today,
        )
        .order_by('-created_at')
        .values('pk')[:1]
    )

    reservations = reservations.annotate(
        has_unpaid_invoices=Exists(unpaid_exists),
        unpaid_today_invoice_id=unpaid_today_invoice_id,
    )

    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    search_query = request.GET.get('search')

    # If no filters applied at all, default to today
    has_filters = any([start_date, end_date, search_query, payment_method])
    if not has_filters:
        today_date = timezone.localdate()
        start_date = today_date.strftime('%Y-%m-%d')
        end_date = today_date.strftime('%Y-%m-%d')

    if start_date or end_date:
        start_dt = None
        end_dt = None
        try:
            if start_date:
                start_dt = timezone.make_aware(
                    datetime.combine(date.fromisoformat(start_date), datetime.min.time())
                )
            if end_date:
                end_dt = timezone.make_aware(
                    datetime.combine(date.fromisoformat(end_date), datetime.max.time())
                )
        except ValueError:
            start_dt = None
            end_dt = None

        if start_dt:
            reservations = reservations.filter(check_in__gte=start_dt)
        if end_dt:
            reservations = reservations.filter(check_in__lte=end_dt)

    if search_query:
        from django.db.models import Q
        reservations = reservations.filter(
            Q(guest__name_ar__icontains=search_query) |
            Q(guest__name_en__icontains=search_query) |
            Q(room__room_number__icontains=search_query) |
            Q(id__icontains=search_query)
        )

    if payment_method:
        reservations = reservations.filter(payment_method=payment_method)

    reservations = reservations.order_by('-created_at')

    paginator = Paginator(reservations, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    row_start = page_obj.start_index() if page_obj.paginator.count else 0

    context = {
        'reservations': page_obj,
        'page_obj': page_obj,
        'is_paginated': True,
        'selected_payment_method': payment_method,
        'start_date': start_date,
        'end_date': end_date,
        'search_query': search_query,
        'row_start': row_start,
    }

    return render(request, 'reservations/list.html', context)


@login_required
def reservation_detail(request, pk):
    """
    Reservation detail view
    """
    if not request.user.check_permission('view_reservation'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')
    
    reservation = get_object_or_404(
        Reservation.objects.select_related('guest', 'room')
        .prefetch_related(
            'edit_logs',
            'invoices',
            'invoices__edit_logs',
        ),
        pk=pk
    )
    
    context = {
        'reservation': reservation,
        'edit_logs': reservation.edit_logs.all(),
        'today': timezone.localdate(),
    }
    
    return render(request, 'reservations/detail.html', context)


@login_required
def reservation_renew(request, pk):
    """Renew/extend an active reservation by adding renewal charges to the existing invoice."""
    if not request.user.check_permission('change_reservation'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    reservation = get_object_or_404(
        Reservation.objects.select_related('guest', 'room').prefetch_related('invoices'),
        pk=pk,
    )

    next_url = _get_safe_next_url(request, default=reverse('core:dashboard'))

    # Hourly (5 hours) reservations are fixed-duration and cannot be renewed.
    if reservation.is_hourly_booking:
        messages.error(request, _('لا يمكن تجديد حجز 5 ساعات | Cannot renew a 5-hour booking'))
        return redirect(next_url)

    # Do not allow renew for checked-out reservations
    if reservation.actual_check_out is not None:
        messages.error(request, _('لا يمكن تجديد حجز تم تسجيل خروجه | Cannot renew a checked-out reservation'))
        return redirect('core:dashboard')

    if request.method == 'POST':
        form = ReservationRenewForm(request.POST)
        if form.is_valid():
            days = int(form.cleaned_data['days'])
            paid_now = (form.cleaned_data.get('paid_now') or 'yes')
            selected_payment_method = form.cleaned_data.get('payment_method')

            with transaction.atomic():
                today = timezone.localdate()
                base_date = reservation.check_out or today
                if base_date < today:
                    base_date = today

                old_check_out = reservation.check_out
                reservation.check_out = base_date + timedelta(days=days)
                reservation.modified_by = request.user
                reservation.modified_at = timezone.now()
                reservation.save()

                # Simple audit note
                ReservationEditLog.objects.create(
                    reservation=reservation,
                    edited_by=request.user,
                    note=(
                        f"تم تجديد الحجز: تمت زيادة {days} يوم | تم تعديل تاريخ الخروج من {old_check_out} إلى {reservation.check_out}"
                        f" | الدفع الآن: {paid_now} | طريقة الدفع: {selected_payment_method or 'غير مدفوع'}"
                    ),
                )

                # Get the ORIGINAL/LATEST invoice for this reservation
                # Instead of creating a new invoice, we'll add to the existing one
                original_invoice = reservation.invoices.order_by('created_at').first()
                
                if not original_invoice:
                    messages.error(request, _('لا توجد فاتورة للحجز | No invoice found for this reservation'))
                    return redirect(next_url)

                from invoices.models import InvoiceItem, Payment

                # Add renewal item to the ORIGINAL invoice (not a new invoice)
                # Description includes room number for clarity in reports
                renewal_item = InvoiceItem.objects.create(
                    invoice=original_invoice,
                    description_ar=f'تجديد إقامة - الغرفة {reservation.room.room_number} - {days} ليلة إضافية',
                    description_en=f'Renewal - Room {reservation.room.room_number} - {days} additional night(s)',
                    quantity=days,
                    unit_price=reservation.price_per_day,
                )

                # Recalculate invoice totals (this will include the new item)
                original_invoice.calculate_totals()
                
                # Update payment method if provided and it's different
                if paid_now == 'yes' and selected_payment_method:
                    original_invoice.payment_method = selected_payment_method
                
                original_invoice.save(update_fields=['subtotal', 'tax_amount', 'total', 'payment_method'])

                # Create payment if paid now
                if paid_now == 'yes':
                    # Calculate the amount for THIS renewal only (not the full invoice)
                    renewal_amount = renewal_item.total
                    
                    Payment.objects.create(
                        invoice=original_invoice,
                        amount=renewal_amount,
                        payment_method=selected_payment_method or 'cash',
                        payment_date=today,
                        created_by=request.user,
                        note=_(f"دفع تجديد - {days} ليلة إضافية للغرفة {reservation.room.room_number}")
                    )
                    
                    # Update invoice payment tracking
                    original_invoice.update_payment_status()

            if paid_now == 'yes':
                messages.success(request, _('تم التجديد وإضافة مبلغ الليالي الإضافية إلى الحساب بنجاح | Renewed and added charges to account'))
            else:
                messages.warning(request, _('تم التجديد لكن لم يتم الدفع الآن (غير مدفوع) | Renewed but not paid now (unpaid)'))

            auto_print_url = reverse('invoices:auto_print', kwargs={'pk': original_invoice.pk})
            if next_url:
                return redirect(f"{auto_print_url}?{urlencode({'next': next_url})}")
            return redirect(auto_print_url)
    else:
        form = ReservationRenewForm(initial={
            'days': 1,
            'paid_now': 'yes',
            'payment_method': reservation.payment_method or 'cash',
        })

    context = {
        'title': _('تجديد | Renew'),
        'reservation': reservation,
        'form': form,
        'next_url': next_url,
    }
    return render(request, 'reservations/renew.html', context)


@login_required
def reservation_late_charge(request, pk):
    """Create an optional late-checkout charge invoice dated today (employee-driven after 3 PM)."""
    if not request.user.check_permission('change_reservation'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    reservation = get_object_or_404(
        Reservation.objects.select_related('guest', 'room').prefetch_related('invoices'),
        pk=pk,
    )

    next_url = _get_safe_next_url(request, default=reverse('core:dashboard'))

    # Hourly (5 hours) reservations do not support late-charge in the nightly flow.
    if reservation.is_hourly_booking:
        messages.error(request, _('رسوم التأخير غير متاحة لحجز 5 ساعات | Late charge is not available for 5-hour bookings'))
        return redirect(next_url)

    # Must be an active stay
    if reservation.actual_check_out is not None:
        messages.error(request, _('لا يمكن احتساب تأخير لحجز تم تسجيل خروجه | Cannot late-charge a checked-out reservation'))
        return redirect(next_url)

    local_now = timezone.localtime(timezone.now())
    today = timezone.localdate()

    # Enforce time rule: after 3:00 PM
    from datetime import time as dt_time
    if local_now.time() < dt_time(15, 0):
        messages.warning(request, _('رسوم التأخير متاحة بعد 3:00 PM | Late charge is available after 3:00 PM'))
        return redirect(next_url)

    # Only if the reservation has started and is due to check out today
    if reservation.check_in and reservation.check_in > local_now:
        messages.error(request, _('هذا الحجز لم يبدأ بعد | This reservation has not started yet'))
        return redirect(next_url)
    if reservation.check_out != today:
        messages.error(request, _('هذا الحجز ليس موعد خروجه اليوم | Reservation is not due to check out today'))
        return redirect(next_url)

    from invoices.models import InvoiceItem

    # Prevent duplicate late charges for same reservation on same day
    existing_item = InvoiceItem.objects.filter(
        invoice__reservation=reservation,
        invoice__invoice_date=today,
        description_en='Late checkout',
    ).select_related('invoice').order_by('-invoice__created_at').first()
    if existing_item is not None:
        messages.info(request, _('تم احتساب التأخير لهذا اليوم مسبقًا | Late charge already applied for today'))
        auto_print_url = reverse('invoices:auto_print', kwargs={'pk': existing_item.invoice_id})
        if next_url:
            return redirect(f"{auto_print_url}?{urlencode({'next': next_url})}")
        return redirect(auto_print_url)

    if request.method == 'POST':
        form = ReservationLateChargeForm(request.POST)
        if form.is_valid():
            charge_type = form.cleaned_data['charge_type']
            paid_now = (form.cleaned_data.get('paid_now') or 'yes')
            selected_payment_method = form.cleaned_data.get('payment_method')
            custom_amount = form.cleaned_data.get('custom_amount')

            # Compute unit price
            from decimal import Decimal

            price_per_day = reservation.price_per_day or Decimal('0.00')
            if charge_type == 'half_day':
                unit_price = (price_per_day / Decimal('2'))
            elif charge_type in {'full_day', 'extra_day'}:
                unit_price = price_per_day
            elif charge_type == 'custom':
                unit_price = custom_amount
            else:
                messages.error(request, _('اختيار غير صحيح | Invalid choice'))
                return redirect('core:dashboard')

            with transaction.atomic():
                old_check_out = reservation.check_out

                def _fmt_date(value):
                    return value.isoformat() if value else '-'

                # If employee chose "extra day", extend planned checkout by 1 day.
                if charge_type == 'extra_day':
                    reservation.check_out = (reservation.check_out or today) + timedelta(days=1)
                    reservation.modified_by = request.user
                    reservation.modified_at = timezone.now()
                    reservation.save(update_fields=['check_out', 'modified_by', 'modified_at'])

                note_parts = [
                    "تم إضافة رسوم تأخير",
                    f"النوع: {charge_type}",
                    f"سعر الليلة: {price_per_day}",
                    f"السعر المطبق: {unit_price}",
                    f"الدفع الآن: {paid_now}",
                    f"طريقة الدفع: {selected_payment_method or 'غير مدفوع'}",
                ]
                if charge_type == 'extra_day':
                    note_parts.append(
                        f"تاريخ الخروج من {_fmt_date(old_check_out)} إلى {_fmt_date(reservation.check_out)}"
                    )

                ReservationEditLog.objects.create(
                    reservation=reservation,
                    edited_by=request.user,
                    note=(
                        " | ".join(note_parts)
                    ),
                )

                last_invoice = reservation.invoices.order_by('-created_at').first()
                hotel_choice = getattr(last_invoice, 'hotel_choice', None) or 'hotel1'
                language = _get_invoice_language_from_user(request)

                invoice_payment_method = (
                    selected_payment_method
                    if paid_now == 'yes'
                    else Invoice.PAYMENT_METHOD_UNPAID
                )
                invoice = Invoice.objects.create(
                    invoice_number='',
                    reservation=reservation,
                    payment_method=invoice_payment_method,
                    invoice_type='daily',
                    language=language,
                    hotel_choice=hotel_choice,
                    invoice_date=today,
                )

                InvoiceItem.objects.create(
                    invoice=invoice,
                    description_ar='تأخير خروج',
                    description_en='Late checkout',
                    quantity=1,
                    unit_price=unit_price,
                )

                invoice.calculate_totals()
                invoice.save(update_fields=['subtotal', 'tax_amount', 'total'])

                if paid_now == 'yes':
                    from invoices.models import Payment
                    Payment.objects.create(
                        invoice=invoice,
                        amount=invoice.total,
                        payment_method=selected_payment_method or 'cash',
                        payment_date=today,
                        created_by=request.user,
                        note=_("دفع رسوم تأخير")
                    )

            if paid_now == 'yes':
                messages.success(request, _('تم احتساب رسوم التأخير وإضافة دفعة اليوم | Late charge created and added to today\'s totals'))
            else:
                messages.warning(request, _('تم احتساب رسوم التأخير لكن لم يتم الدفع الآن (غير مدفوع) | Late charge created but not paid now (unpaid)'))
            auto_print_url = reverse('invoices:auto_print', kwargs={'pk': invoice.pk})
            if next_url:
                return redirect(f"{auto_print_url}?{urlencode({'next': next_url})}")
            return redirect(auto_print_url)
    else:
        form = ReservationLateChargeForm(initial={
            'paid_now': 'yes',
            'payment_method': reservation.payment_method or 'cash',
            'charge_type': 'half_day',
        })

    context = {
        'title': _('رسوم تأخير خروج | Late checkout charge'),
        'reservation': reservation,
        'form': form,
        'next_url': next_url,
    }
    return render(request, 'reservations/late_charge.html', context)


@login_required
def reservation_create(request):
    """
    Create a new reservation with guest information
    """
    if not request.user.check_permission('add_reservation'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    next_url = _get_safe_next_url(request)

    selected_guest = None

    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            # If a specific guest was selected (e.g. via "Create Invoice" from guest detail)
            guest_pk = form.cleaned_data.get('guest_pk')
            if guest_pk:
                selected_guest = Guest.objects.filter(pk=guest_pk).first()
                if not selected_guest:
                    messages.error(request, _('النزيل المحدد غير موجود'))
                    # fall through to render the form with errors/messages
                else:
                    guest = selected_guest
                    # Update guest info (only when user provided values)
                    if form.cleaned_data.get('guest_name_ar'):
                        guest.name_ar = form.cleaned_data['guest_name_ar']
                    if form.cleaned_data.get('guest_tribe'):
                        guest.tribe = form.cleaned_data['guest_tribe']
                    if form.cleaned_data.get('guest_phone'):
                        guest.phone = form.cleaned_data['guest_phone']
                    if form.cleaned_data.get('guest_id_type'):
                        guest.id_type = form.cleaned_data['guest_id_type']
                    if form.cleaned_data.get('guest_date_of_birth'):
                        guest.date_of_birth = form.cleaned_data['guest_date_of_birth']

                    if form.cleaned_data.get('guest_id_issue_date'):
                        guest.id_issue_date = form.cleaned_data['guest_id_issue_date']
                    if form.cleaned_data.get('guest_id_expiry_date'):
                        guest.id_expiry_date = form.cleaned_data['guest_id_expiry_date']
                    if form.cleaned_data.get('guest_nationality'):
                        guest.nationality = form.cleaned_data['guest_nationality']

                    # Auto-calculate id_issue_date from id_expiry_date if not provided
                    if (not guest.id_issue_date or guest.id_issue_date == '') and guest.id_expiry_date:
                        guest.id_issue_date = _calculate_issue_date(
                            guest.id_expiry_date,
                            guest.id_type,
                            guest.nationality
                        )

                    guest.save()

                    # Create reservation
                    reservation = form.save(commit=False)
                    # Keep check_out empty until manual checkout by staff.
                    if reservation.booking_type != Reservation.BOOKING_TYPE_HOURLY_5:
                        reservation.check_out = None
                    reservation.id_image_front = form.cleaned_data.get('id_image_front') or ''
                    reservation.id_image_back = form.cleaned_data.get('id_image_back') or ''
                    if guest.id_type == 'passport':
                        reservation.id_image_back = ''
                    reservation.id_image_combined = _combine_base64_images(
                        reservation.id_image_front,
                        reservation.id_image_back
                    )
                    reservation.guest = guest
                    reservation.created_by = request.user
                    reservation.save()

                    # Update room status to occupied
                    room = reservation.room
                    room.status = 'occupied'
                    room.save()

                    # Create invoice automatically
                    from invoices.models import Invoice, InvoiceItem
                    from datetime import datetime

                    # Generate invoice number (per hotel)
                    hotel_choice = form.cleaned_data.get('invoice_hotel_choice') or 'hotel1'
                    prefix = 'INV' if hotel_choice == 'hotel1' else 'INV-A'
                    current_year = datetime.now().year
                    last_invoice = Invoice.objects.filter(
                        invoice_number__startswith=f'{prefix}-{current_year}-'
                    ).order_by('-invoice_number').first()

                    if last_invoice:
                        last_number = int(last_invoice.invoice_number.split('-')[-1])
                        new_number = last_number + 1
                    else:
                        new_number = 1

                    invoice_number = f'{prefix}-{current_year}-{new_number:06d}'

                    # Create invoice
                    invoice = Invoice.objects.create(
                        invoice_number=invoice_number,
                        reservation=reservation,
						payment_method=reservation.payment_method,
                        invoice_type='daily',
                        language='ar',
                        hotel_choice=hotel_choice
                    )

                    # Create invoice items
                    is_hourly = reservation.is_hourly_booking
                    duration = 1 if is_hourly else reservation.duration_days
                    price_per_day = reservation.price_per_day

                    # Main accommodation item
                    InvoiceItem.objects.create(
                        invoice=invoice,
                        description_ar=f'{reservation.room} (5 ساعات)' if is_hourly else f'{reservation.room}',
                        description_en=f'{reservation.room} (5 hours)' if is_hourly else f'{reservation.room}',
                        quantity=duration,
                        unit_price=price_per_day
                    )

                    # Additional charges if any
                    if reservation.additional_charges > 0:
                        InvoiceItem.objects.create(
                            invoice=invoice,
                            description_ar='رسوم إضافية',
                            description_en='Additional Charges',
                            quantity=1,
                            unit_price=reservation.additional_charges
                        )

                    # Discount if any
                    if reservation.discount > 0:
                        InvoiceItem.objects.create(
                            invoice=invoice,
                            description_ar='خصم',
                            description_en='Discount',
                            quantity=1,
                            unit_price=-reservation.discount
                        )

                    # Calculate invoice totals
                    invoice.calculate_totals()
                    invoice.save()

                    # Create Payment record if method is not 'unpaid'
                    if reservation.payment_method != 'unpaid':
                        from invoices.models import Payment
                        to_pay = invoice.total
                        if to_pay > 0:
                            Payment.objects.create(
                                invoice=invoice,
                                amount=to_pay,
                                payment_method=reservation.payment_method,
                                payment_date=timezone.localdate(),
                                created_by=request.user,
                                note=_("دفعة أولية عند الحجز")
                            )

                    messages.success(request, _('تم إضافة الحجز والفاتورة بنجاح'))

                    # Redirect to auto-print page (and return to dashboard if `next` is provided)
                    auto_print_url = reverse('invoices:auto_print', kwargs={'pk': invoice.pk})
                    if next_url:
                        return redirect(f"{auto_print_url}?{urlencode({'next': next_url})}")
                    return redirect(auto_print_url)

            # Otherwise: Get or create guest by ID number
            if not guest_pk:
                guest_id_number = (form.cleaned_data.get('guest_id_number') or '').strip()

                if not guest_id_number:
                    messages.error(request, _('يرجى إدخال رقم الهوية'))
                else:
                    # NOTE: id_number is not unique in DB (legacy data may contain duplicates).
                    # Avoid get()/get_or_create() which can raise MultipleObjectsReturned.
                    existing = list(
                        Guest.objects.filter(id_number=guest_id_number)
                        .order_by('-updated_at', '-created_at', '-pk')[:2]
                    )

                    if existing:
                        guest = existing[0]
                        if len(existing) > 1:
                            messages.warning(
                                request,
                                _('تنبيه: يوجد أكثر من نزيل بنفس رقم الهوية. سيتم استخدام أحدث سجل.')
                            )
                    else:
                        guest = Guest.objects.create(
                            id_number=guest_id_number,
                            name_ar=form.cleaned_data.get('guest_name_ar', '') or '',
                            tribe=form.cleaned_data.get('guest_tribe', '') or '',
                            phone=form.cleaned_data.get('guest_phone', '') or '',
                            id_type=form.cleaned_data.get('guest_id_type') or 'national_id',
                            date_of_birth=form.cleaned_data.get('guest_date_of_birth') or None,
                            id_issue_date=form.cleaned_data.get('guest_id_issue_date') or None,
                            id_expiry_date=form.cleaned_data.get('guest_id_expiry_date') or None,
                            nationality=form.cleaned_data.get('guest_nationality', '') or '',
                        )

                    # Update guest info (only when user provided values)
                    if form.cleaned_data.get('guest_name_ar'):
                        guest.name_ar = form.cleaned_data['guest_name_ar']
                    if form.cleaned_data.get('guest_tribe'):
                        guest.tribe = form.cleaned_data['guest_tribe']
                    if form.cleaned_data.get('guest_phone'):
                        guest.phone = form.cleaned_data['guest_phone']
                    if form.cleaned_data.get('guest_id_type'):
                        guest.id_type = form.cleaned_data['guest_id_type']
                    if form.cleaned_data.get('guest_date_of_birth'):
                        guest.date_of_birth = form.cleaned_data['guest_date_of_birth']

                    if form.cleaned_data.get('guest_id_issue_date'):
                        guest.id_issue_date = form.cleaned_data['guest_id_issue_date']
                    if form.cleaned_data.get('guest_id_expiry_date'):
                        guest.id_expiry_date = form.cleaned_data['guest_id_expiry_date']
                    if form.cleaned_data.get('guest_nationality'):
                        guest.nationality = form.cleaned_data['guest_nationality']

                    # Auto-calculate id_issue_date from id_expiry_date if not provided
                    if (not guest.id_issue_date or guest.id_issue_date == '') and guest.id_expiry_date:
                        guest.id_issue_date = _calculate_issue_date(
                            guest.id_expiry_date,
                            guest.id_type,
                            guest.nationality
                        )

                    guest.save()

                    # Create reservation
                    reservation = form.save(commit=False)
                    reservation.id_image_front = form.cleaned_data.get('id_image_front') or ''
                    reservation.id_image_back = form.cleaned_data.get('id_image_back') or ''
                    if guest.id_type == 'passport':
                        reservation.id_image_back = ''
                    reservation.id_image_combined = _combine_base64_images(
                        reservation.id_image_front,
                        reservation.id_image_back
                    )
                    reservation.guest = guest
                    reservation.created_by = request.user
                    reservation.save()

                    # Update room status to occupied
                    room = reservation.room
                    room.status = 'occupied'
                    room.save()

                    # Create invoice automatically
                    from invoices.models import Invoice, InvoiceItem
                    from datetime import datetime

                    # Generate invoice number (per hotel)
                    hotel_choice = form.cleaned_data.get('invoice_hotel_choice') or 'hotel1'
                    prefix = 'INV' if hotel_choice == 'hotel1' else 'INV-A'
                    current_year = datetime.now().year
                    last_invoice = Invoice.objects.filter(
                        invoice_number__startswith=f'{prefix}-{current_year}-'
                    ).order_by('-invoice_number').first()

                    if last_invoice:
                        last_number = int(last_invoice.invoice_number.split('-')[-1])
                        new_number = last_number + 1
                    else:
                        new_number = 1

                    invoice_number = f'{prefix}-{current_year}-{new_number:06d}'

                    # Create invoice
                    invoice = Invoice.objects.create(
                        invoice_number=invoice_number,
                        reservation=reservation,
						payment_method=reservation.payment_method,
                        invoice_type='daily',
                        language='ar',
                        hotel_choice=hotel_choice
                    )

                    # Create invoice items
                    is_hourly = reservation.is_hourly_booking
                    duration = 1 if is_hourly else reservation.duration_days
                    price_per_day = reservation.price_per_day

                    # Main accommodation item
                    InvoiceItem.objects.create(
                        invoice=invoice,
                        description_ar=f'{reservation.room} (5 ساعات)' if is_hourly else f'{reservation.room}',
                        description_en=f'{reservation.room} (5 hours)' if is_hourly else f'{reservation.room}',
                        quantity=duration,
                        unit_price=price_per_day
                    )

                    # Additional charges if any
                    if reservation.additional_charges > 0:
                        InvoiceItem.objects.create(
                            invoice=invoice,
                            description_ar='رسوم إضافية',
                            description_en='Additional Charges',
                            quantity=1,
                            unit_price=reservation.additional_charges
                        )

                    # Discount if any
                    if reservation.discount > 0:
                        InvoiceItem.objects.create(
                            invoice=invoice,
                            description_ar='خصم',
                            description_en='Discount',
                            quantity=1,
                            unit_price=-reservation.discount
                        )

                    # Calculate invoice totals
                    invoice.calculate_totals()
                    invoice.save()

                    # Create Payment record if method is not 'unpaid'
                    if reservation.payment_method != 'unpaid':
                        from invoices.models import Payment
                        to_pay = invoice.total
                        if to_pay > 0:
                            Payment.objects.create(
                                invoice=invoice,
                                amount=to_pay,
                                payment_method=reservation.payment_method,
                                payment_date=timezone.localdate(),
                                created_by=request.user,
                                note=_("دفعة أولية عند الحجز")
                            )

                    messages.success(request, _('تم إضافة الحجز والفاتورة بنجاح'))

                    # Redirect to auto-print page which will print directly to printer
                    auto_print_url = reverse('invoices:auto_print', kwargs={'pk': invoice.pk})
                    if next_url:
                        return redirect(f"{auto_print_url}?{urlencode({'next': next_url})}")
                    return redirect(auto_print_url)
    else:
        guest_id = request.GET.get('guest_id') or request.GET.get('guest_pk')
        room_id = request.GET.get('room')

        initial = {}
        if room_id:
            # Coming from dashboard room tile -> preselect room automatically
            initial['room'] = room_id

        if guest_id:
            selected_guest = Guest.objects.filter(pk=guest_id).first()

        if selected_guest:
            initial.update({
                'guest_pk': selected_guest.pk,
                'guest_name_ar': selected_guest.name_ar,
                'guest_tribe': selected_guest.tribe,
                'guest_phone': selected_guest.phone,
                'guest_id_type': selected_guest.id_type,
                'guest_id_number': selected_guest.id_number,
                'guest_date_of_birth': selected_guest.date_of_birth,
                'guest_id_issue_date': selected_guest.id_issue_date,
                'guest_id_expiry_date': selected_guest.id_expiry_date,
                'guest_nationality': selected_guest.nationality,
            })

        form = ReservationForm(initial=initial) if initial else ReservationForm()

    # Get all guests for autocomplete
    all_guests = Guest.objects.all().order_by('-created_at')[:100]  # Last 100 guests

    context = {
        'form': form,
        'title': _('إضافة حجز جديد | Add New Reservation'),
        'all_guests': all_guests,
        'selected_guest': selected_guest,
        'next_url': next_url,
    }

    return render(request, 'reservations/form.html', context)


@login_required
def reservation_edit(request, pk):
    """
    Edit an existing reservation - Only system administrators can edit
    """
    if not request.user.check_permission('change_reservation'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('reservations:detail', pk=pk)

    reservation = get_object_or_404(Reservation, pk=pk)

    if request.method == 'POST':
        form = ReservationForm(request.POST, instance=reservation)
        if form.is_valid():
            # Capture old values for edit log
            old_values = {
                'room': reservation.room,
                'check_in': reservation.check_in,
                'check_out': reservation.check_out,
                'number_of_guests': reservation.number_of_guests,
                'price_per_day': reservation.price_per_day,
                'payment_method': reservation.payment_method,
                'notes': reservation.notes,
            }
            old_guest = reservation.guest
            old_guest_values = {
                'name_ar': getattr(old_guest, 'name_ar', '') if old_guest else '',
                'tribe': getattr(old_guest, 'tribe', '') if old_guest else '',
                'phone': getattr(old_guest, 'phone', '') if old_guest else '',
                'id_type': getattr(old_guest, 'id_type', '') if old_guest else '',
                'id_number': getattr(old_guest, 'id_number', '') if old_guest else '',
                'date_of_birth': getattr(old_guest, 'date_of_birth', None) if old_guest else None,
                'id_issue_date': getattr(old_guest, 'id_issue_date', None) if old_guest else None,
                'id_expiry_date': getattr(old_guest, 'id_expiry_date', None) if old_guest else None,
                'nationality': getattr(old_guest, 'nationality', '') if old_guest else '',
            }

            reservation = form.save()
            from django.utils import timezone

            reservation.modified_by = request.user
            reservation.modified_at = timezone.now()
            reservation.save(update_fields=['modified_by', 'modified_at'])

            # Update guest info if provided
            if old_guest:
                if form.cleaned_data.get('guest_name_ar'):
                    old_guest.name_ar = form.cleaned_data['guest_name_ar']
                if form.cleaned_data.get('guest_tribe'):
                    old_guest.tribe = form.cleaned_data['guest_tribe']
                if form.cleaned_data.get('guest_phone'):
                    old_guest.phone = form.cleaned_data['guest_phone']
                if form.cleaned_data.get('guest_id_type'):
                    old_guest.id_type = form.cleaned_data['guest_id_type']
                if form.cleaned_data.get('guest_id_number'):
                    old_guest.id_number = form.cleaned_data['guest_id_number']
                if form.cleaned_data.get('guest_date_of_birth'):
                    old_guest.date_of_birth = form.cleaned_data['guest_date_of_birth']
                if form.cleaned_data.get('guest_id_issue_date'):
                    old_guest.id_issue_date = form.cleaned_data['guest_id_issue_date']
                if form.cleaned_data.get('guest_id_expiry_date'):
                    old_guest.id_expiry_date = form.cleaned_data['guest_id_expiry_date']
                if form.cleaned_data.get('guest_nationality'):
                    old_guest.nationality = form.cleaned_data['guest_nationality']
                old_guest.save()

            # Build detailed change note
            changes = []
            def fmt(value):
                if value is None or value == '':
                    return '-'
                if hasattr(value, 'strftime'):
                    return value.strftime('%Y-%m-%d %H:%M') if hasattr(value, 'hour') else value.strftime('%Y-%m-%d')
                return str(value)

            def payment_label(code):
                if not code:
                    return '-'
                mapping = dict(Reservation.PAYMENT_METHOD_CHOICES)
                return str(mapping.get(code, code))

            if old_values['room'] != reservation.room:
                changes.append(f"تم تعديل الغرفة من {fmt(old_values['room'])} إلى {fmt(reservation.room)}")
            if old_values['check_in'] != reservation.check_in:
                changes.append(f"تم تعديل تاريخ الدخول من {fmt(old_values['check_in'])} إلى {fmt(reservation.check_in)}")
            if old_values['check_out'] != reservation.check_out:
                changes.append(f"تم تعديل تاريخ الخروج من {fmt(old_values['check_out'])} إلى {fmt(reservation.check_out)}")
            if old_values['number_of_guests'] != reservation.number_of_guests:
                changes.append(f"تم تعديل عدد النزلاء من {fmt(old_values['number_of_guests'])} إلى {fmt(reservation.number_of_guests)}")
            if old_values['price_per_day'] != reservation.price_per_day:
                changes.append(f"تم تعديل السعر من {fmt(old_values['price_per_day'])} إلى {fmt(reservation.price_per_day)}")
            if old_values['payment_method'] != reservation.payment_method:
                changes.append(
                    f"تم تعديل طريقة الدفع من {payment_label(old_values['payment_method'])} إلى {reservation.get_payment_method_display()}"
                )
            if old_values['notes'] != reservation.notes:
                changes.append("تم تعديل الملاحظات")

            if old_guest:
                if old_guest_values['name_ar'] != old_guest.name_ar:
                    changes.append(f"تم تعديل اسم النزيل من {fmt(old_guest_values['name_ar'])} إلى {fmt(old_guest.name_ar)}")
                if old_guest_values['tribe'] != old_guest.tribe:
                    changes.append(f"تم تعديل القبيلة من {fmt(old_guest_values['tribe'])} إلى {fmt(old_guest.tribe)}")
                if old_guest_values['phone'] != old_guest.phone:
                    changes.append(f"تم تعديل رقم الهاتف من {fmt(old_guest_values['phone'])} إلى {fmt(old_guest.phone)}")
                if old_guest_values['id_number'] != old_guest.id_number:
                    changes.append(f"تم تعديل رقم الهوية من {fmt(old_guest_values['id_number'])} إلى {fmt(old_guest.id_number)}")
                if old_guest_values['date_of_birth'] != old_guest.date_of_birth:
                    changes.append(f"تم تعديل تاريخ الميلاد من {fmt(old_guest_values['date_of_birth'])} إلى {fmt(old_guest.date_of_birth)}")
                if old_guest_values['id_issue_date'] != old_guest.id_issue_date:
                    changes.append(f"تم تعديل تاريخ الإصدار من {fmt(old_guest_values['id_issue_date'])} إلى {fmt(old_guest.id_issue_date)}")
                if old_guest_values['id_expiry_date'] != old_guest.id_expiry_date:
                    changes.append(f"تم تعديل تاريخ الانتهاء من {fmt(old_guest_values['id_expiry_date'])} إلى {fmt(old_guest.id_expiry_date)}")
                if old_guest_values['nationality'] != old_guest.nationality:
                    changes.append(f"تم تعديل الجنسية من {fmt(old_guest_values['nationality'])} إلى {fmt(old_guest.nationality)}")

            if old_values['check_in'] != reservation.check_in or old_values['check_out'] != reservation.check_out:
                def calc_duration(check_in, check_out):
                    if not check_out:
                        return 1
                    check_in_date = check_in.date() if hasattr(check_in, 'date') else check_in
                    days = (check_out - check_in_date).days
                    return days if days > 0 else 1

                if reservation.is_hourly_booking:
                    changes.append("تم تعديل حجز 5 ساعات (يتم احتساب وقت الانتهاء تلقائيًا)")
                else:
                    old_duration = calc_duration(old_values['check_in'], old_values['check_out'])
                    new_duration = reservation.duration_days
                    changes.append(f"تم تعديل مدة الإقامة: كانت {old_duration} ليلة وأصبحت {new_duration} ليلة")

            ReservationEditLog.objects.create(
                reservation=reservation,
                edited_by=request.user,
                note=' | '.join(changes) if changes else _('تم تعديل الحجز')
            )

            # Update invoice totals to reflect new stay duration
            from invoices.models import InvoiceItem, InvoiceEditLog
            from django.utils import timezone
            invoice = reservation.invoices.order_by('-created_at').first()
            if invoice:
                is_hourly = reservation.is_hourly_booking
                duration = 1 if is_hourly else reservation.duration_days
                room_str = str(reservation.room)

                def is_accommodation_item(item):
                    ar = (item.description_ar or '')
                    en = (item.description_en or '')
                    return ar.startswith(room_str) or en.startswith(room_str)

                # Update accommodation line (match by room description, fallback to first item)
                items = list(invoice.items.all())
                updated = False
                for item in items:
                    if is_accommodation_item(item):
                        item.quantity = duration
                        item.unit_price = reservation.price_per_day
                        item.description_ar = f'{reservation.room} (5 ساعات)' if is_hourly else f'{reservation.room}'
                        item.description_en = f'{reservation.room} (5 hours)' if is_hourly else f'{reservation.room}'
                        item.total = item.quantity * item.unit_price
                        item.save(update_fields=['description_ar', 'description_en', 'quantity', 'unit_price', 'total'])
                        updated = True
                        break
                if not updated and items:
                    item = items[0]
                    item.quantity = duration
                    item.unit_price = reservation.price_per_day
                    item.description_ar = f'{reservation.room} (5 ساعات)' if is_hourly else f'{reservation.room}'
                    item.description_en = f'{reservation.room} (5 hours)' if is_hourly else f'{reservation.room}'
                    item.total = item.quantity * item.unit_price
                    item.save(update_fields=['description_ar', 'description_en', 'quantity', 'unit_price', 'total'])

                invoice.calculate_totals()
                invoice.modified_by = request.user
                invoice.modified_at = timezone.now()
                invoice.save(update_fields=['subtotal', 'tax_amount', 'total', 'modified_by', 'modified_at'])

                invoice_note_parts = []
                if old_values['check_in'] != reservation.check_in or old_values['check_out'] != reservation.check_out:
                    if reservation.is_hourly_booking:
                        invoice_note_parts.append("تم تعديل حجز 5 ساعات")
                    else:
                        old_duration = calc_duration(old_values['check_in'], old_values['check_out'])
                        new_duration = reservation.duration_days
                        invoice_note_parts.append(f"تم تعديل مدة الإقامة من {old_duration} ليلة إلى {new_duration} ليلة")
                if old_values['price_per_day'] != reservation.price_per_day:
                    invoice_note_parts.append(f"تم تعديل السعر من {fmt(old_values['price_per_day'])} إلى {fmt(reservation.price_per_day)}")

                if request.POST.get('save_print'):
                    InvoiceEditLog.objects.create(
                        invoice=invoice,
                        edited_by=request.user,
                        note=' | '.join(invoice_note_parts) if invoice_note_parts else _('تعديل الحجز أدى إلى تحديث الفاتورة')
                    )

            if form.is_valid():
                reservation.id_image_front = form.cleaned_data.get('id_image_front') or ''
                reservation.id_image_back = form.cleaned_data.get('id_image_back') or ''
                if reservation.guest and reservation.guest.id_type == 'passport':
                    reservation.id_image_back = ''
                reservation.id_image_combined = _combine_base64_images(
                    reservation.id_image_front,
                    reservation.id_image_back
                )
                reservation.save(update_fields=['id_image_front', 'id_image_back', 'id_image_combined'])

            messages.success(request, _('تم تحديث الحجز بنجاح'))
            if request.POST.get('save_print') and invoice:
                return redirect('invoices:auto_print', pk=invoice.pk)
            return redirect('reservations:detail', pk=reservation.pk)
    else:
        guest = reservation.guest
        initial = {
            'guest_pk': guest.pk if guest else None,
            'guest_name_ar': getattr(guest, 'name_ar', '') if guest else '',
            'guest_tribe': getattr(guest, 'tribe', '') if guest else '',
            'guest_phone': getattr(guest, 'phone', '') if guest else '',
            'guest_id_type': getattr(guest, 'id_type', '') if guest else '',
            'guest_id_number': getattr(guest, 'id_number', '') if guest else '',
            'guest_date_of_birth': getattr(guest, 'date_of_birth', None) if guest else None,
            'guest_id_issue_date': getattr(guest, 'id_issue_date', None) if guest else None,
            'guest_id_expiry_date': getattr(guest, 'id_expiry_date', None) if guest else None,
            'guest_nationality': getattr(guest, 'nationality', '') if guest else '',
        }
        form = ReservationForm(instance=reservation, initial=initial)

    # Get all guests for autocomplete
    all_guests = Guest.objects.all().order_by('-created_at')[:100]  # Last 100 guests

    context = {
        'form': form,
        'reservation': reservation,
        'title': _('تعديل الحجز'),
        'all_guests': all_guests,
    }

    return render(request, 'reservations/form.html', context)


@login_required
def reservation_change_room(request, pk):
    """
    Change the room for an existing reservation.
    Only allows moving to an 'available' room.
    Preserves original check-in date.
    """
    if not request.user.check_permission('change_reservation'):
        messages.error(request, _('ليس لديك صلاحية لتغيير الغرفة'))
        return redirect('core:dashboard')
    
    reservation = get_object_or_404(Reservation, pk=pk)
    
    # Only allow changing active reservations (not checked out)
    if reservation.actual_check_out:
         messages.error(request, _('لا يمكن تغيير غرفة لحجز تم تسجيل خروجه'))
         return redirect('reservations:detail', pk=pk)
    
    # Also ensure current room is occupied by this reservation
    if reservation.room.status != 'occupied':
        pass # Allow even if status mismatch, usually safe to correct


    if request.method == 'POST':
        new_room_id = request.POST.get('new_room')
        reason = request.POST.get('reason', '').strip()
        
        if not new_room_id:
            messages.error(request, _('يرجى اختيار الغرفة الجديدة'))
        else:
            from core.models import Room
            new_room = get_object_or_404(Room, pk=new_room_id)
            
            if new_room.status != 'available':
                 messages.error(request, _('عذراً، الغرفة المختارة لم تعد متاحة'))
            else:
                old_room = reservation.room
                
                # Update Room Objects
                # 1. Free up the old room
                old_room.status = 'available'  # Or 'cleaning' if policy dictates, but usually swap is immediate
                old_room.save()
                
                # 2. Occupy the new room
                new_room.status = 'occupied'
                new_room.save()
                
                # 3. Update Reservation
                reservation.room = new_room
                if reason:
                    # Append reason to notes
                    stamp = timezone.now().strftime('%Y-%m-%d %H:%M')
                    new_note = f"\n[{stamp}] تم تغيير الغرفة من {old_room.room_number} إلى {new_room.room_number}. السبب: {reason}"
                    reservation.notes = (reservation.notes or "") + new_note
                
                reservation.save()
                
                messages.success(request, _(f'تم تغيير الغرفة بنجاح من {old_room.room_number} إلى {new_room.room_number}'))
                
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                return redirect('core:dashboard')

    # GET: Show form
    # Fetch all available rooms
    from core.models import Room
    available_rooms = Room.objects.filter(status='available').order_by('room_number')
    
    context = {
        'reservation': reservation,
        'available_rooms': available_rooms,
        'next_url': request.GET.get('next'),
    }
    return render(request, 'reservations/change_room.html', context)


@login_required
def reservation_delete(request, pk):
    """
    Delete a reservation
    """
    if not request.user.check_permission('delete_reservation'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    reservation = get_object_or_404(Reservation, pk=pk)

    if request.method == 'POST':
        reservation.delete()
        messages.success(request, _('تم حذف الحجز بنجاح'))
        return redirect('reservations:list')

    context = {
        'reservation': reservation,
    }

    return render(request, 'reservations/delete_confirm.html', context)


def _normalize_col_name(name):
    return re.sub(r'[^a-z0-9]', '', (name or '').lower())


def _combine_base64_images(front_data_url, back_data_url):
    """Combine two data URL images side-by-side and return a PNG data URL.

    If one image is missing, return the other as-is.
    """
    if not front_data_url and not back_data_url:
        return ''
    if front_data_url and not back_data_url:
        return front_data_url
    if back_data_url and not front_data_url:
        return back_data_url

    try:
        from PIL import Image
    except Exception:
        return front_data_url or back_data_url

    def _open_data_url(data_url):
        if not data_url:
            return None
        if ',' in data_url:
            _, b64 = data_url.split(',', 1)
        else:
            b64 = data_url
        try:
            raw = base64.b64decode(b64)
        except Exception:
            return None
        return Image.open(BytesIO(raw))

    front_img = _open_data_url(front_data_url)
    back_img = _open_data_url(back_data_url)
    if front_img is None or back_img is None:
        return front_data_url or back_data_url

    front_img = front_img.convert('RGB')
    back_img = back_img.convert('RGB')

    target_h = max(front_img.height, back_img.height)

    def _resize_to_height(img, height):
        if img.height == height:
            return img
        ratio = height / float(img.height)
        new_w = max(1, int(img.width * ratio))
        return img.resize((new_w, height), Image.LANCZOS)

    front_resized = _resize_to_height(front_img, target_h)
    back_resized = _resize_to_height(back_img, target_h)

    total_w = front_resized.width + back_resized.width
    combined = Image.new('RGB', (total_w, target_h), (255, 255, 255))
    combined.paste(front_resized, (0, 0))
    combined.paste(back_resized, (front_resized.width, 0))

    out = BytesIO()
    combined.save(out, format='PNG', optimize=True)
    encoded = base64.b64encode(out.getvalue()).decode('ascii')
    return f"data:image/png;base64,{encoded}"


def _calculate_issue_date(expiry_date, id_type, nationality):
    """
    Calculate issue_date from expiry_date based on ID type and nationality.

    Rules:
    - Passports: 10 years before expiry
    - Omani National IDs: 5 years before expiry
    - Omani Residence Cards: 2 years before expiry
    - Other nationalities: 2 years before expiry (default)
    """
    if not expiry_date:
        return None

    def subtract_years(d, years):
        if not d:
            return None
        try:
            return d.replace(year=d.year - years)
        except ValueError:
            return d.replace(month=2, day=28, year=d.year - years)

    # Normalize nationality
    nat_upper = str(nationality or '').upper().strip()

    # Determine years to subtract based on ID type and nationality
    if id_type == 'passport':
        years_to_subtract = 10
    elif nat_upper in {'OMN', 'OMAN', 'OM'}:
        # Omani IDs: National ID = 5 years, Residence = 2 years
        years_to_subtract = 5 if id_type == 'national_id' else 2
    else:
        # Other nationalities: default to 2 years
        years_to_subtract = 2

    return subtract_years(expiry_date, years_to_subtract)


def _find_column(columns, patterns):
    """
    Find a column by pattern matching.
    Tries exact matches first, then partial matches.
    """
    normalized = {_normalize_col_name(col): col for col in columns}

    # First pass: exact matches (for more specific patterns like 'generalback')
    for pattern in patterns:
        for key, original in normalized.items():
            if key == pattern:
                return original

    # Second pass: partial matches (for less specific patterns)
    for pattern in patterns:
        for key, original in normalized.items():
            if pattern in key:
                return original

    return None


def _pick_table(cursor, preferred_table):
    if preferred_table:
        return preferred_table
    tables = [
        row.table_name
        for row in cursor.tables()
        if row.table_type == 'TABLE' and not row.table_name.startswith('MSys')
    ]
    return tables[0] if tables else None


def _pick_mdb_path():
    paths_raw = getattr(settings, 'PLUSTEK_MDB_PATHS', '')
    paths = [p.strip() for p in paths_raw.split(';') if p.strip()]
    primary = getattr(settings, 'PLUSTEK_MDB_PATH', '')
    if primary:
        paths.insert(0, primary)
    existing = [(p, os.path.getmtime(p)) for p in paths if os.path.exists(p)]
    if not existing:
        return None
    existing.sort(key=lambda x: x[1], reverse=True)
    return existing[0][0]


def _resolve_image_path(value, mdb_path):
    if not value:
        return None
    path = str(value).strip()
    if not path:
        return None
    if os.path.isabs(path) and os.path.exists(path):
        return path
    # Try relative to MDB folder
    mdb_dir = os.path.dirname(mdb_path)
    rel_path = os.path.join(mdb_dir, path)
    if os.path.exists(rel_path):
        return rel_path
    # Try configured image directory
    image_dir = getattr(settings, 'PLUSTEK_IMAGE_DIR', '')
    if image_dir:
        image_path = os.path.join(image_dir, path)
        if os.path.exists(image_path):
            return image_path
    return None


def _find_latest_image_file(want_back=None):
    """Find image files inside PLUSTEK_IMAGE_DIR.

    want_back:
      - True  => return a best-effort "back" image
      - False => return a best-effort "front" image
      - None  => return the latest image regardless

    Notes:
    - Some scanners don't include "back" tokens in filenames. In that case:
        * back  => newest image
        * front => second-newest image (if exists)
    """
    image_dir = getattr(settings, 'PLUSTEK_IMAGE_DIR', '')
    if not image_dir or not os.path.exists(image_dir):
        return None

    exts = {'.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff'}
    back_tokens = ('back', 'rear', 'reverse', 'side2', 'backside', 'bk')

    def is_back_name(filename: str) -> bool:
        lower = (filename or '').lower()
        return any(tok in lower for tok in back_tokens)

    all_files = []  # (mtime, fullpath, is_back)

    for root, _, files in os.walk(image_dir):
        for name in files:
            _, ext = os.path.splitext(name.lower())
            if ext not in exts:
                continue
            full = os.path.join(root, name)
            try:
                mtime = os.path.getmtime(full)
            except Exception:
                continue
            all_files.append((mtime, full, is_back_name(name)))

    if not all_files:
        return None

    all_files.sort(key=lambda it: it[0])  # oldest -> newest

    if want_back is None:
        return all_files[-1][1]

    back_files = [it for it in all_files if it[2]]
    front_files = [it for it in all_files if not it[2]]

    if want_back is True:
        # If we can identify back by filename, take newest "back".
        if back_files:
            return back_files[-1][1]
        # Otherwise assume newest image is the back side.
        return all_files[-1][1]

    # want_back is False:
    # If we can identify front by filename (i.e., "not back"), take newest "front".
    if front_files:
        return front_files[-1][1]

    # If every file looks like back (or tokens are misleading), best effort:
    # pick second-newest as "front" when possible.
    if len(all_files) >= 2:
        return all_files[-2][1]
    return all_files[-1][1]


def _get_latest_record(cursor, table, columns):
    order_date = _find_column(columns, ['date'])
    order_time = _find_column(columns, ['time'])
    order_index = _find_column(columns, ['index', 'id'])

    order_parts = []
    if order_index:
        order_parts.append(f'[{order_index}] DESC')
    if order_date:
        order_parts.append(f'[{order_date}] DESC')
    if order_time:
        order_parts.append(f'[{order_time}] DESC')

    sql = f'SELECT TOP 1 * FROM [{table}]'
    if order_parts:
        sql += ' ORDER BY ' + ', '.join(order_parts)
    row = cursor.execute(sql).fetchone()
    if not row:
        return None, order_date, order_time, order_index
    record = {columns[i]: row[i] for i in range(len(columns))}
    return record, order_date, order_time, order_index


def _get_recent_records(cursor, table, columns, limit=8):
    """Return up to `limit` most-recent records (newest first).

    This is more robust than relying on only the single latest row because some
    scanner setups may write front/back into separate rows or update rows with a delay.
    """
    limit = max(1, int(limit or 1))
    order_date = _find_column(columns, ['date'])
    order_time = _find_column(columns, ['time'])
    order_index = _find_column(columns, ['index', 'id'])

    order_parts = []
    if order_index:
        order_parts.append(f'[{order_index}] DESC')
    if order_date:
        order_parts.append(f'[{order_date}] DESC')
    if order_time:
        order_parts.append(f'[{order_time}] DESC')

    sql = f'SELECT TOP {limit} * FROM [{table}]'
    if order_parts:
        sql += ' ORDER BY ' + ', '.join(order_parts)

    rows = cursor.execute(sql).fetchall()
    if not rows:
        return [], order_date, order_time, order_index

    records = []
    for row in rows:
        records.append({columns[i]: row[i] for i in range(len(columns))})
    return records, order_date, order_time, order_index


def _make_record_stamp(record, columns):
    keys = [
        _find_column(columns, ['index', 'id']),
        _find_column(columns, ['date']),
        _find_column(columns, ['time']),
        _find_column(columns, ['document', 'idnumber', 'passport']),
        _find_column(columns, ['firstname', 'first']),
        _find_column(columns, ['lastname', 'last', 'surname']),
        _find_column(columns, ['dateofbirth', 'birth', 'dob']),
        _find_column(columns, ['validuntil', 'expiry', 'expire', 'expiration']),
    ]
    parts = []
    for key in keys:
        if key:
            parts.append(str(record.get(key) or '').strip())
    raw = '|'.join(parts)
    return hashlib.md5(raw.encode('utf-8')).hexdigest()


def _build_guest_payload(record, columns):
    col_first = _find_column(columns, ['firstname', 'first'])
    col_last = _find_column(columns, ['lastname', 'last', 'surname'])
    col_doc = _find_column(columns, ['document', 'passport', 'idnumber', 'id'])
    col_nat = _find_column(columns, ['nationality', 'country'])
    col_birth = _find_column(columns, ['dateofbirth', 'birth', 'dob'])
    col_mrz1 = _find_column(columns, ['mrz1'])
    # Support both English and Arabic column names for issue date
    col_issue = _find_column(columns, ['issuedate', 'issue', 'تاريخ الإصدار', 'اصدار', 'date of issue'])
    col_expiry = _find_column(columns, ['validuntil', 'expiry', 'expire', 'expiration', 'تاريخ الانتهاء', 'انتهاء'])

    first_name = record.get(col_first) if col_first else None
    last_name = record.get(col_last) if col_last else None
    id_number = record.get(col_doc) if col_doc else None
    nationality = record.get(col_nat) if col_nat else None
    birth_val = record.get(col_birth) if col_birth else None
    mrz1_val = record.get(col_mrz1) if col_mrz1 else None
    issue_val = record.get(col_issue) if col_issue else None
    expiry_val = record.get(col_expiry) if col_expiry else None

    def parse_date(value):
        if value is None or value == '':
            return None
        if isinstance(value, date):
            return value
        if isinstance(value, datetime):
            return value.date()
        s = str(value).strip()
        if not s:
            return None
        if s.isdigit() and len(s) == 8:
            try:
                return datetime.strptime(s, '%Y%m%d').date()
            except Exception:
                return None
        for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y'):
            try:
                return datetime.strptime(s, fmt).date()
            except Exception:
                continue
        return None

    def subtract_years(d, years):
        if not d:
            return None
        try:
            return d.replace(year=d.year - years)
        except ValueError:
            return d.replace(month=2, day=28, year=d.year - years)

    full_name = str(first_name).strip() if first_name else ''
    tribe = ''
    if last_name:
        last_name_clean = str(last_name).strip()
        if full_name:
            full_name = f"{full_name} {last_name_clean}".strip()
        else:
            full_name = last_name_clean

    nat_val = str(nationality).strip() if nationality is not None else ''
    nat_upper = nat_val.upper()
    nationality_map = {
        'OMN': 'Oman',
        'OMAN': 'Oman',
        'KSA': 'Saudi Arabia',
        'SAU': 'Saudi Arabia',
        'UAE': 'United Arab Emirates',
        'ARE': 'United Arab Emirates',
        'QAT': 'Qatar',
        'BHR': 'Bahrain',
        'KWT': 'Kuwait',
        'YEM': 'Yemen',
        'EGY': 'Egypt',
        'IRQ': 'Iraq',
        'JOR': 'Jordan',
        'LBN': 'Lebanon',
        'SYR': 'Syria',
        'TUN': 'Tunisia',
        'DZA': 'Algeria',
        'MAR': 'Morocco',
        'PAK': 'Pakistan',
        'IND': 'India',
        'BGD': 'Bangladesh',
        'PHL': 'Philippines',
        'NPL': 'Nepal',
        'LKA': 'Sri Lanka',
        'CHN': 'China',
        'JPN': 'Japan',
        'KOR': 'South Korea',
        'USA': 'United States',
        'GBR': 'United Kingdom',
        'FRA': 'France',
        'DEU': 'Germany',
        'ITA': 'Italy',
        'ESP': 'Spain',
        'TUR': 'Turkey',
        'IRN': 'Iran',
        'RUS': 'Russia',
    }
    nat_upper = nat_val.upper()
    if nat_upper in nationality_map:
        nat_val = nationality_map[nat_upper]

    nat_upper = nat_val.upper()
    doc_col_normalized = _normalize_col_name(col_doc) if col_doc else ''
    mrz1_text = str(mrz1_val).strip().upper() if mrz1_val else ''
    doc_val_str = str(record.get(col_doc) or '').strip().upper() if col_doc else ''

    # Determine ID type
    # IMPORTANT: Be conservative when classifying "passport".
    # Many scanner/MDB schemas name the document number column "Passport" even for national IDs/residence.
    # Using the *column name* to infer passport will misclassify IDs and can cause the UI to skip/clear the back image.
    is_passport = (
        mrz1_text.startswith('P<')
        or ('PASSPORT' in doc_val_str)
        or ('جواز' in doc_val_str)
    )
    if is_passport:
        id_type = 'passport'
    elif 'RESIDENCE' in doc_col_normalized or 'RESIDENCE' in doc_val_str or 'إقامة' in doc_val_str:
        id_type = 'residence'
    elif nat_upper in {'OMN', 'OMAN', 'OM'}:
        id_type = 'national_id'
    else:
        # Default to national ID unless we have explicit passport/residence signals.
        # Rationale: many scanner configurations populate nationality for *all* documents;
        # assuming "passport" when nationality is present would incorrectly hide/back-clear the back image.
        # If you need to override this behavior, set guest_id_type manually from the UI.
        id_type = 'national_id'

    birth_date = parse_date(birth_val)
    issue_date = parse_date(issue_val)
    expiry_date = parse_date(expiry_val)

    if id_type == 'passport':
        full_name = str(first_name).strip() if first_name else ''
        tribe = str(last_name).strip() if last_name else ''
        return {
            'guest_name_ar': full_name,
            'guest_tribe': tribe,
            'guest_id_number': str(id_number).strip() if id_number is not None else '',
            'guest_nationality': nat_val,
            'guest_id_type': id_type,
            'guest_date_of_birth': birth_date.isoformat() if birth_date else '',
            'guest_id_issue_date': issue_date.isoformat() if issue_date else '',
            'guest_id_expiry_date': expiry_date.isoformat() if expiry_date else '',
        }
    elif id_type != 'passport' and full_name and not tribe and nat_upper in {'OMN', 'OMAN', 'OM'}:
        parts = [p for p in full_name.split(' ') if p]
        if len(parts) >= 2:
            first = parts[0]
            second = parts[1]
            first_upper = first.upper().strip('.')
            if first_upper == 'AL' and len(parts) >= 3:
                tribe = f"{first} {second}".strip()
                full_name = ' '.join(parts[2:])
            else:
                tribe = first
                full_name = ' '.join(parts[1:])
    elif id_type != 'passport' and full_name and not tribe and nat_upper not in {'OMN', 'OMAN', 'OM'}:
        parts = [p for p in full_name.split(' ') if p]
        if len(parts) > 1:
            tribe = parts[0]
            full_name = ' '.join(parts[1:])

    # birth_date, issue_date, expiry_date already assigned above

    if not issue_date and expiry_date:
        # Calculate issue_date from expiry_date based on ID type and nationality
        if id_type == 'passport':
            # Passports: 10 years validity
            years_to_subtract = 10
        elif nat_upper in {'OMN', 'OMAN', 'OM'}:
            # Omani IDs: National ID = 5 years, Residence = 2 years
            years_to_subtract = 5 if id_type == 'national_id' else 2
        else:
            # Other nationalities: default to 2 years
            years_to_subtract = 2
        issue_date = subtract_years(expiry_date, years_to_subtract)

    return {
        'guest_name_ar': full_name,
        'guest_tribe': tribe,
        'guest_id_number': str(id_number).strip() if id_number is not None else '',
        'guest_nationality': nat_val,
        'guest_id_type': id_type,
        'guest_date_of_birth': birth_date.isoformat() if birth_date else '',
        'guest_id_issue_date': issue_date.isoformat() if issue_date else '',
        'guest_id_expiry_date': expiry_date.isoformat() if expiry_date else '',
    }


@csrf_exempt
def scan_import_guest(request):
    # --- DEBUG LOGGING START ---
    try:
        with open('agent_debug.log', 'a') as f:
            import datetime
            ts = datetime.datetime.now().isoformat()
            f.write(f"[{ts}] REQUEST: {request.method} Path: {request.path}\n")
            if request.FILES:
                f.write(f"[{ts}] FILES: {list(request.FILES.keys())}\n")
                for k, v in request.FILES.items():
                    f.write(f"[{ts}] - {k}: {v.name} ({v.size} bytes)\n")
            else:
                f.write(f"[{ts}] NO FILES UPLOADED\n")
    except Exception as e:
        print(f"Logging failed: {e}")
    # --- DEBUG LOGGING END ---

    """
    Import guest data from generic Plustek scanner MDB file.

    Supports local path or uploaded file via Agent script (API Endpoint).
    """
    # Permission check skipped for POST from Agent (authenticated via other means or trusted IP? 
    # For simplicity in this local network app, if it's a POST with file, we assume it's the agent.
    # But ideally we should require auth. The agent script can use a dedicated user or token.
    # Or we just rely on session if the user runs the script... but script is standalone.
    # We will exempt CSRF for the agent upload and maybe check a simple token or just IP.
    
    from django.core.cache import cache
    
    # 1. HANDLE AGENT UPLOAD (POST)
    # Check if ANY file is uploaded, effectively
    if request.method == 'POST' and request.FILES:

        try:
            if 'mdb_file' in request.FILES:
                uploaded_file = request.FILES['mdb_file']
            else:
                # Fallback: take the first file found
                uploaded_file = next(iter(request.FILES.values()))

            import tempfile

            import shutil
            
            uploaded_file = request.FILES['mdb_file']
            temp_dir = tempfile.mkdtemp()
            # Force filename for predictability
            temp_path = os.path.join(temp_dir, 'Result.mdb')
            
            with open(temp_path, 'wb+') as destination:
                for chunk in uploaded_file.chunks():
                    destination.write(chunk)
            
            # Parse it immediately
            conn_str = (
                r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
                f"DBQ={temp_path};"
            )
            # Try to connect and parse
            try:
                import pyodbc
                conn = pyodbc.connect(conn_str)
                cursor = conn.cursor()
                table_name = _get_first_user_table(cursor)
                
                if table_name:
                    # Get latest
                    cols = [col.column_name for col in cursor.columns(table=table_name)]
                    order_col = None
                    for candidate in ['ScanDate', 'Date', 'ID', 'AutoID', 'Index']:
                        if candidate in cols:
                            order_col = candidate
                            break
                    sql = f"SELECT TOP 1 * FROM [{table_name}]"
                    if order_col: sql += f" ORDER BY [{order_col}] DESC"
                    
                    cursor.execute(sql)
                    row = cursor.fetchone()
                    
                    if row:
                        col_names = [c[0] for c in cursor.description]
                        data = dict(zip(col_names, row))
                        parsed = _parse_scanner_row(data, temp_path)

                        # 3. Handle Uploaded Images (from Agent)
                        import uuid
                        from django.core.files.storage import default_storage
                        uploaded_images = {}
                        for valid_key in ['front_image', 'back_image']:
                            if valid_key in request.FILES:
                                img_file = request.FILES[valid_key]
                                ext = os.path.splitext(img_file.name)[1]
                                filename = f"scans/agent/{uuid.uuid4()}{ext}"
                                saved_path = default_storage.save(filename, img_file)
                                uploaded_images[valid_key] = default_storage.url(saved_path)
                        
                        if 'front_image' in uploaded_images:
                            parsed['id_image_front'] = uploaded_images['front_image']
                            parsed['is_remote_image'] = True 
                        
                        if 'back_image' in uploaded_images:
                            parsed['id_image_back'] = uploaded_images['back_image']
                        
                        # Cache the result GLOBALLY so any receptionist can pick it up
                        # This fixes the issue where Scanner PC (Agent) has different IP than Reception PC
                        from django.core.cache import cache
                        cache.set('latest_scan_result', parsed, timeout=300) # Keep for 5 mins
                        
                        conn.close()
                        shutil.rmtree(temp_dir, ignore_errors=True)
                        return JsonResponse({'success': True, 'stored': True, 'message': 'Data received and cached globally'})
                
                conn.close()
            except Exception as e:
                pass
                
            shutil.rmtree(temp_dir, ignore_errors=True)
            return JsonResponse({'success': False, 'error': 'Processing failed'})
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': f"Upload failed: {str(e)}"})

    # 2. HANDLE BROWSER REQUEST (GET)
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': _('Authentication required')}, status=401)

    if not request.user.check_permission('manage_reservations'):
        return JsonResponse({'success': False, 'error': _('ليس لديك صلاحية للوصول إلى هذه الصفحة')}, status=403)

    # A) Check GLOBAL Cache first (Data from Agent)
    cached_data = cache.get('latest_scan_result')
    
    if cached_data:
        # Check timestamps or just return latest?
        # User wants "It just works". Let's return the latest.
        # We can optionally clear it if needed, but keeping it allows re-filling form.
        return JsonResponse({
            'success': True,
            'has_new': True,
            'source': 'agent',
            'guest': cached_data
        })

    # B) Fallback to Server Local Path (Old method)
    mdb_path = _pick_mdb_path()
    if not mdb_path:
        return JsonResponse({
            'success': True, 
            'has_new': False, 
            'scanner_available': False,
            'message': _('لا توجد بيانات جديدة (الماسح غير متصل)')
        })

    # ... Existing logic for local file ...
    try:
        import pyodbc
    except Exception:
        import sys
        return JsonResponse({
            'success': True,
            'has_new': False,
            'scanner_available': False,
            'error': _('مكتبة pyodbc غير مثبتة'),
            'python': sys.executable,
        })

    driver = getattr(settings, 'PLUSTEK_MDB_DRIVER', 'Microsoft Access Driver (*.mdb, *.accdb)')
    preferred_table = request.GET.get('table') or getattr(settings, 'PLUSTEK_MDB_TABLE', '')
    since = request.GET.get('since')
    init_only = request.GET.get('init') == '1'

    conn = None
    table = None
    columns = None
    record = None

    try:
        with _SCAN_MDB_LOCK:
            conn = pyodbc.connect(
                f'DRIVER={{{driver}}};DBQ={mdb_path};',
                timeout=5
            )
            cursor = conn.cursor()
            table = _pick_table(cursor, preferred_table)
            if not table:
                return JsonResponse({
                    'success': True, 
                    'has_new': False,
                    'scanner_available': True,
                    'error': _('لم يتم العثور على أي جداول داخل ملف القارئ')
                })

            columns = [row.column_name for row in cursor.columns(table=table)]
            record, _order_date, _order_time, _order_index = _get_latest_record(cursor, table, columns)
    except Exception as exc:
        # Return success with no data instead of error to avoid repeated failed requests
        return JsonResponse({
            'success': True, 
            'has_new': False,
            'scanner_available': False,
            'error': str(exc)
        })
    finally:
        try:
            if conn:
                conn.close()
        except Exception:
            pass

    if not record:
        return JsonResponse({
            'success': True, 
            'has_new': False,
            'scanner_available': True,
            'message': _('لا توجد بيانات في ملف القارئ')
        })

    guest_payload = _build_guest_payload(record, columns)
    record_stamp = _make_record_stamp(record, columns)
    if init_only:
        return JsonResponse({
            'success': True, 
            'has_new': False, 
            'stamp': record_stamp, 
            'table': table,
            'scanner_available': True
        })

    if since and record_stamp and record_stamp == since:
        return JsonResponse({
            'success': True, 
            'has_new': False, 
            'stamp': record_stamp, 
            'table': table,
            'scanner_available': True
        })

    return JsonResponse({
        'success': True,
        'has_new': True,
        'guest': guest_payload,
        'stamp': record_stamp,
        'table': table,
        'scanner_available': True
    })


@login_required
def scan_latest_image(request):
    if not request.user.check_permission('manage_reservations'):
        return JsonResponse({'success': False, 'error': _('ليس لديك صلاحية للوصول إلى هذه الصفحة')}, status=403)

    mdb_path = _pick_mdb_path()
    if not mdb_path:
        return JsonResponse({'success': False, 'error': _('مسار ملف القارئ غير مُحدد')}, status=400)

    try:
        import pyodbc
    except Exception:
        import sys
        return JsonResponse({
            'success': False,
            'error': _('مكتبة pyodbc غير مثبتة'),
            'python': sys.executable,
        }, status=500)

    driver = getattr(settings, 'PLUSTEK_MDB_DRIVER', 'Microsoft Access Driver (*.mdb, *.accdb)')
    preferred_table = request.GET.get('table') or getattr(settings, 'PLUSTEK_MDB_TABLE', '')
    image_kind = (request.GET.get('kind') or 'general').lower()

    image_columns = {
        'general': ['general'],
        'ir': ['ir'],
        'uv': ['uv'],
        'general_back': ['generalback', 'general_back', 'generalbackside', 'back'],
        'ir_back': ['irback', 'ir_back', 'irbackside'],
        'uv_back': ['uvback', 'uv_back', 'uvbackside'],
        'pdf417': ['pdf417'],
    }

    conn = None
    table = None
    columns = None
    records = None

    try:
        with _SCAN_MDB_LOCK:
            conn = pyodbc.connect(
                f'DRIVER={{{driver}}};DBQ={mdb_path};',
                timeout=5
            )
            cursor = conn.cursor()
            table = _pick_table(cursor, preferred_table)
            if not table:
                return JsonResponse({'success': False, 'error': _('لم يتم العثور على أي جداول داخل ملف القارئ')}, status=404)

            columns = [row.column_name for row in cursor.columns(table=table)]
            records, _order_date, _order_time, _order_index = _get_recent_records(cursor, table, columns, limit=10)
    except Exception as exc:
        return JsonResponse({'success': False, 'error': str(exc)}, status=500)
    finally:
        try:
            if conn:
                conn.close()
        except Exception:
            pass

    try:
        if not records:
            return JsonResponse({'success': False, 'error': _('لا توجد بيانات في ملف القارئ')}, status=404)

        # Default to newest record for debug context
        record = records[0]

        want_back = image_kind.endswith('_back') or image_kind in {'general_back', 'ir_back', 'uv_back'}

        # Debug: Log all available columns (only in DEBUG)
        if getattr(settings, 'DEBUG', False):
            print(f"[SCAN_IMAGE] Requested kind: {image_kind} (want_back={want_back})")
            print(f"[SCAN_IMAGE] Available columns: {columns}")

        # Get the specific patterns for this image kind
        ordered_cols = image_columns.get(image_kind, [])
        if getattr(settings, 'DEBUG', False):
            print(f"[SCAN_IMAGE] Patterns for '{image_kind}': {ordered_cols}")

        # Build candidate columns: prioritize specific patterns first
        candidate_cols = ordered_cols.copy()

        # Add fallback columns only if not already in ordered_cols.
        # IMPORTANT: when requesting a *_back image, do NOT fallback to front columns.
        if want_back:
            fallback_cols = ['generalback', 'irback', 'uvback', 'pdf417']
        else:
            fallback_cols = ['general', 'ir', 'uv', 'pdf417']
        for col in fallback_cols:
            if col not in candidate_cols:
                candidate_cols.append(col)

        if getattr(settings, 'DEBUG', False):
            print(f"[SCAN_IMAGE] Candidate columns to search: {candidate_cols}")

        image_path = None
        found_col = None
        found_source = None
        record_used = None

        def looks_back(col_name: str, path: str) -> bool:
            n = _normalize_col_name(col_name)
            base = os.path.basename(path or '').lower()
            return ('back' in n) or ('rear' in n) or ('back' in base) or ('rear' in base)

        # Try up to N recent records to avoid missing back when the latest row is front-only.
        for rec_i, rec in enumerate(records[:10]):
            record_used = rec_i
            record = rec

            # 1) DB mapped search (by column name patterns)
            for key in candidate_cols:
                col = _find_column(columns, [key])
                if col:
                    if getattr(settings, 'DEBUG', False):
                        print(f"[SCAN_IMAGE] Found column '{col}' for pattern '{key}' (rec#{rec_i})")
                    image_path = _resolve_image_path(record.get(col), mdb_path)
                    if image_path:
                        if getattr(settings, 'DEBUG', False):
                            print(f"[SCAN_IMAGE] Resolved image path: {image_path} (rec#{rec_i})")
                        found_col = col
                        found_source = 'db-mapped'
                        break
                    else:
                        if getattr(settings, 'DEBUG', False):
                            print(f"[SCAN_IMAGE] Column '{col}' found but no valid image path. Value: {record.get(col)} (rec#{rec_i})")
            if image_path:
                break

            # 2) DB detected search (scan all values that resolve to real files)
            resolved = []
            for c in columns:
                p = _resolve_image_path(record.get(c), mdb_path)
                if p:
                    resolved.append((c, p))

            if resolved:
                back_candidates = [(c, p) for c, p in resolved if looks_back(c, p)]
                front_candidates = [(c, p) for c, p in resolved if not looks_back(c, p)]

                picked = None

                def newest(items):
                    return max(items, key=lambda it: os.path.getmtime(it[1])) if items else None

                def oldest(items):
                    return min(items, key=lambda it: os.path.getmtime(it[1])) if items else None

                try:
                    if want_back:
                        # Only accept explicit back markers when available.
                        if back_candidates:
                            picked = newest(back_candidates)
                        # If multiple images exist but none marked, assume newest is back.
                        elif len(resolved) >= 2:
                            picked = newest(resolved)
                        else:
                            picked = None
                    else:
                        # Prefer explicit front markers; else assume oldest is front.
                        picked = newest(front_candidates) or oldest(resolved)
                except Exception:
                    picked = None

                if picked:
                    found_col, image_path = picked
                    found_source = 'db-detected'
                    if getattr(settings, 'DEBUG', False):
                        print(f"[SCAN_IMAGE] Picked image via detection: col={found_col}, path={image_path} (rec#{rec_i})")
                    break

        # Final fallback: pick latest image file from directory with back/front preference.
        if not image_path:
            if getattr(settings, 'DEBUG', False):
                print(f"[SCAN_IMAGE] No image found in DB values, trying directory fallback (want_back={want_back})...")
            image_path = _find_latest_image_file(want_back=want_back)
            if image_path:
                found_source = 'dir-fallback'
                if getattr(settings, 'DEBUG', False):
                    print(f"[SCAN_IMAGE] Found fallback image: {image_path}")

        if not image_path:
            if getattr(settings, 'DEBUG', False):
                print(f"[SCAN_IMAGE] ERROR: No image found for kind '{image_kind}'")
            return JsonResponse({
                'success': False,
                'error': _('لم يتم العثور على صورة في سجل القارئ'),
                'debug': {
                    'kind': image_kind,
                    'columns': columns,
                    'patterns': ordered_cols,
                }
            }, status=404)

        mime_type, guessed_ext = mimetypes.guess_type(image_path)
        mime_type = mime_type or 'application/octet-stream'
        with open(image_path, 'rb') as f:
            data = f.read()
        encoded = base64.b64encode(data).decode('ascii')
        if getattr(settings, 'DEBUG', False):
            print(f"[SCAN_IMAGE] Successfully encoded image: {len(encoded)} bytes")
        return JsonResponse({
            'success': True,
            'mime': mime_type,
            'data': encoded,
            # extra fields (safe): help diagnose which source we picked
            'source': found_source,
            'column': found_col,
            'record_used': record_used,
            'filename': os.path.basename(image_path) if image_path else None,
        })
    except Exception as exc:
        return JsonResponse({'success': False, 'error': str(exc)}, status=500)


