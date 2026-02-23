"""
Views for core app
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.db.models import Sum, Count, Q, Prefetch, Exists, OuterRef, Subquery
from datetime import datetime, timedelta
from urllib.parse import urlencode
from .models import Room, SystemSettings
from reservations.models import Reservation
from invoices.models import Invoice, InvoiceItem, InvoiceEditLog, Payment
from guests.models import Guest
from expenses.models import Expense
from .forms import QuickBookingForm, RoomCreateForm, RoomPriceForm
from decimal import Decimal, InvalidOperation
from django.core.paginator import Paginator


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
def dashboard(request):
    """
    Main dashboard view
    """
    today = timezone.localtime(timezone.now()).date()

    # Get statistics
    total_rooms = Room.objects.count()
    available_rooms = Room.objects.filter(status='available').count()
    occupied_rooms = Room.objects.filter(status='occupied').count()

    # Count active reservations (check-in date <= today <= check-out)
    today_start = timezone.make_aware(datetime.combine(today, datetime.min.time()))
    today_end = timezone.make_aware(datetime.combine(today, datetime.max.time()))

    active_reservations = Reservation.objects.filter(
        check_in__lte=today_end,
        check_out__gte=today
    ).count()


    # Get revenue statistics from ACTUAL PAYMENTS (not just invoices)
    # This includes renewal payments and partial payments
    payments_today = Payment.objects.filter(payment_date=today)
    
    today_revenue_agg = payments_today.aggregate(
        cash=Sum('amount', filter=Q(payment_method='cash')),
        visa=Sum('amount', filter=Q(payment_method='visa')),
        bank_transfer=Sum('amount', filter=Q(payment_method='bank_transfer')),
        total=Sum('amount'),
    )

    today_revenue_cash = today_revenue_agg.get('cash') or Decimal('0.00')
    today_revenue_visa = today_revenue_agg.get('visa') or Decimal('0.00')
    today_revenue_bank_transfer = today_revenue_agg.get('bank_transfer') or Decimal('0.00')
    today_revenue = today_revenue_agg.get('total') or Decimal('0.00')

    today_expenses_qs = Expense.objects.filter(expense_date=today)
    
    # Calculate expenses paid by CASH only (to subtract from daily cash revenue)
    today_expenses_cash = today_expenses_qs.filter(payment_method='cash').aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    # Calculate total expenses (for reporting)
    total_expenses_all = today_expenses_qs.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

    # Net Calculation: 
    # Usually "Net" implies Revenue - Expenses. 
    # If the user wants to see "Cash in Drawer", it should be Cash Revenue - Cash Expenses.
    # User requested: "Custody expenses should NOT reduce daily cash revenue".
    # So we will subtract only CASH expenses from the TOTAL revenue? Or from CASH revenue?
    # Given the context of "Daily Net" often meaning "What's in the box + Bank", 
    # let's subtract only relevant expenses.
    
    # If we assume 'today_net' is "Net Profit for today" (Revenue - Expenses):
    # Then we should subtract all expenses.
    # BUT user said "Custody... should not reduce daily cash revenue".
    # This implies he is looking at the "Cash" number or the "Net" number as a cash-equivalent.
    
    # Let's adjust 'today_expenses' variable to be used in the substraction to ONLY include 'cash' expenses?
    # Or clearly separate them.
    
    # Based on request: "Expenses paid by Custody should NOT reduce the daily cash revenue appearing in the report".
    # The 'today_revenue' includes Cash + Visa + Bank.
    # If I pay an expense by 'Custody' (external fund) or 'Bank', it shouldn't reduce 'Cash in Hand'.
    # If `today_net` is supposed to be "Total Net Profit", we subtract everything.
    # If `today_net` is supposed to be "Cash Net", we subtract only cash expenses from Cash Revenue.
    
    # Let's try to interpret "Net" as "Net Cash Flow" for the dashboard often used for closing the shift.
    today_expenses = today_expenses_cash 
    
    # We will use Total Revenue - Cash Expenses. 
    # Wait, if I receive 100 Visa and 0 Cash, and pay 10 Cash expense. Net is 90? 
    # If I pay 10 Custody, Net is 100. Correct.
    # So we subtract only expenses that actually take money OUT of the daily flow (which is usually just Cash expenses, 
    # as Bank expenses are rare in this context or handled externally).
    
    today_net = today_revenue - today_expenses


    month_revenue = (
        Invoice.objects.filter(invoice_date__year=today.year, invoice_date__month=today.month)
        .exclude(payment_method=Invoice.PAYMENT_METHOD_UNPAID)
        .aggregate(total=Sum('total'))['total']
        or Decimal('0.00')
    )

    year_revenue = (
        Invoice.objects.filter(invoice_date__year=today.year)
        .exclude(payment_method=Invoice.PAYMENT_METHOD_UNPAID)
        .aggregate(total=Sum('total'))['total']
        or Decimal('0.00')
    )

    # Get recent reservations (always show today's records only)
    period = 'day'
    base_date = today
    date_str = today.strftime('%Y-%m-%d')
    only_invoices = request.GET.get('only_invoices') in ['1', 'true', 'on']

    settle_token = '[SETTLED_FROM_UNPAID]'
    settled_from_unpaid_exists = InvoiceEditLog.objects.filter(
        invoice_id=OuterRef('pk'),
        note__startswith=settle_token,
    )

    invoice_qs = (
        Invoice.objects.annotate(settled_from_unpaid=Exists(settled_from_unpaid_exists))
        # PERFORMANCE: Do NOT prefetch edit_logs - use count instead
        .annotate(edit_logs_count=Count('edit_logs', distinct=True))
        .order_by('-invoice_date', '-created_at')
    )

    local_now = timezone.localtime(timezone.now())
    # PERFORMANCE: select_related for FK, prefetch for reverse FK with optimized queryset
    recent_reservations = Reservation.objects.select_related(
        'guest', 'room'
    ).only(
        'id', 'guest_id', 'room_id', 'booking_type', 'check_in', 'check_out', 
        'actual_check_out', 'created_at', 'payment_method', 'guest__name_ar', 'guest__tribe',
        'room__room_number', 'room__room_type'
    ).prefetch_related(
        Prefetch('invoices', queryset=invoice_qs)
    )


    # Attach a flag used by templates to highlight reservations with unpaid invoices.
    unpaid_exists = Invoice.objects.filter(
        reservation_id=OuterRef('pk'),
        payment_method=Invoice.PAYMENT_METHOD_UNPAID,
    )

    # Also attach an unpaid invoice id for *today* only (used to show the "Pay" button
    # on dashboard/reservations tables).
    unpaid_today_invoice_id = Subquery(
        Invoice.objects.filter(
            reservation_id=OuterRef('pk'),
            payment_method=Invoice.PAYMENT_METHOD_UNPAID,
            invoice_date=today,
        )
        .order_by('-created_at')
        .values('pk')[:1]
    )

    recent_reservations = recent_reservations.annotate(
        has_unpaid_invoices=Exists(unpaid_exists),
        unpaid_today_invoice_id=unpaid_today_invoice_id,
    )

    # NOTE: Avoid SQLite __date lookups on DateTimeField.
    # They rely on Django's custom SQLite functions (django_datetime_cast_date, etc.)
    # which can crash with "user-defined function raised exception" if any stored
    # datetime values are malformed. Use inclusive/exclusive datetime ranges instead.
    from datetime import time
    local_tz = timezone.get_current_timezone()

    def _day_range(d):
        start = timezone.make_aware(datetime.combine(d, time.min), local_tz)
        end = start + timedelta(days=1)
        return start, end

    if not period and not date_str:
        # Default view: show only active stays today
        recent_reservations = recent_reservations.filter(
            actual_check_out__isnull=True,
            check_in__lte=local_now,
        ).filter(
            Q(check_out__isnull=True) | Q(check_out__gte=today)
        )
    elif period == 'day' or date_str:
        # Date filter: show reservations created on the selected date
        start_dt, end_dt = _day_range(base_date)
        recent_reservations = recent_reservations.filter(
            created_at__gte=start_dt,
            created_at__lt=end_dt,
        )
    elif period == 'week':
        week_start = base_date - timedelta(days=6)
        start_dt, _ = _day_range(week_start)
        _, end_dt = _day_range(base_date)
        recent_reservations = recent_reservations.filter(
            created_at__gte=start_dt,
            created_at__lt=end_dt,
        )
    elif period == 'month':
        month_start = base_date.replace(day=1)
        if base_date.month == 12:
            next_month = base_date.replace(year=base_date.year + 1, month=1, day=1)
        else:
            next_month = base_date.replace(month=base_date.month + 1, day=1)
        start_dt, _ = _day_range(month_start)
        end_dt, _ = _day_range(next_month)
        recent_reservations = recent_reservations.filter(
            created_at__gte=start_dt,
            created_at__lt=end_dt,
        )

    if only_invoices:
        recent_reservations = recent_reservations.filter(invoices__isnull=False).distinct()

    # Fetch recent reservations (PERFORMANCE: limit to 20, keep as queryset)
    recent_reservations_list = recent_reservations.order_by('-created_at')[:20]

    # PERFORMANCE: Keep as list only after fetching to avoid lazy evaluation issues
    recent_reservations = list(recent_reservations_list)

    # Get all rooms (PERFORMANCE: only load necessary fields)
    rooms = Room.objects.only('id', 'room_number', 'status').prefetch_related(
        'reservations'  # Only current occupied reservation will be accessed via get_current_reservation()
    ).all()

    # --- Checkout alerts (12:00) + optional late-charge action (after 15:00) ---
    # Business rule:
    # - Official checkout time: 13:00 (1 PM)
    # - Alert time: 12:00
    # - Late-charge action becomes available after 15:00 (3 PM) and is employee-driven
    from datetime import time as dt_time

    local_now = timezone.localtime(timezone.now())
    show_checkout_alerts = local_now.time() >= dt_time(12, 0)
    show_late_charge_actions = local_now.time() >= dt_time(15, 0)
    checkout_alerts = []
    if show_checkout_alerts:
        # Only guests who are actually "in the room":
        # - room is occupied
        # - reservation is not actually checked-out
        # - reservation has already started (check_in <= now)
        # - planned checkout date is today
        alerts_qs = (
            Reservation.objects.select_related('guest', 'room')
            .filter(
                room__status='occupied',
                actual_check_out__isnull=True,
                check_out=today,
                check_in__lte=local_now,
            )
            .order_by('room__room_number', '-check_in')
        )


        # Unpaid flag for checkout alert table.
        alerts_qs = alerts_qs.annotate(
            has_unpaid_invoices=Exists(unpaid_exists),
            unpaid_today_invoice_id=unpaid_today_invoice_id,
        )

        # Prevent creating multiple late charges for the same reservation on the same day.
        late_charged_ids = set(
            InvoiceItem.objects.filter(
                invoice__reservation__in=alerts_qs,
                invoice__invoice_date=today,
                description_en='Late checkout',
            )
            .values_list('invoice__reservation_id', flat=True)
            .distinct()
        )

        checkout_alerts = list(alerts_qs)
        for r in checkout_alerts:
            # Attach a convenience flag for the template.
            r.has_late_charge_today = (r.pk in late_charged_ids)

    context = {
        'today': today,
        # Statistics cards hidden per user request
        # 'total_rooms': total_rooms,
        # 'available_rooms': available_rooms,
        # 'occupied_rooms': occupied_rooms,
        # 'active_reservations': active_reservations,
        'today_revenue': today_revenue,
        'today_revenue_cash': today_revenue_cash,
        'today_revenue_visa': today_revenue_visa,
        'today_revenue_bank_transfer': today_revenue_bank_transfer,
        'today_expenses': today_expenses,
        'today_net': today_net,
        'month_revenue': month_revenue,
        'year_revenue': year_revenue,
        'recent_reservations': recent_reservations,
        'rooms': rooms,
        'checkout_alerts': checkout_alerts,
        'show_checkout_alerts': show_checkout_alerts,
        'show_late_charge_actions': show_late_charge_actions,
        'selected_period': period,
        'selected_date': base_date.strftime('%Y-%m-%d') if base_date else '',
        'only_invoices': only_invoices,
    }

    return render(request, 'core/dashboard.html', context)


@login_required
def rooms_list(request):
    """
    List all rooms
    """
    if not request.user.check_permission('view_room'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    status = request.GET.get('status')

    rooms = Room.objects.all().order_by('room_number')

    if status:
        rooms = rooms.filter(status=status)
    
    room_type = request.GET.get('room_type')
    if room_type:
        rooms = rooms.filter(room_type=room_type)

    total_rooms = Room.objects.count()
    available_rooms = Room.objects.filter(status='available').count()
    occupied_rooms = Room.objects.filter(status='occupied').count()
    maintenance_rooms = Room.objects.filter(status='maintenance').count()
    
    paginator = Paginator(rooms, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'rooms': page_obj,
        'page_obj': page_obj,
        'is_paginated': True,
        'selected_status': status,
        # Statistics cards hidden per user request
        # 'total_rooms': total_rooms,
        # 'available_rooms': available_rooms,
        # 'occupied_rooms': occupied_rooms,
        # 'maintenance_rooms': maintenance_rooms,
    }

    return render(request, 'core/rooms_list.html', context)


@login_required
def room_create(request):
    if not request.user.check_permission('add_room'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:rooms')

    if request.method == 'POST':
        form = RoomCreateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, _('تمت إضافة الغرفة بنجاح'))
            return redirect('core:rooms')
    else:
        form = RoomCreateForm()

    return render(request, 'core/room_form.html', {
        'form': form,
        'title': _('إضافة غرفة | Add Room'),
    })


@login_required
def room_update_price(request, room_id):
    if not request.user.check_permission('change_room'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:rooms')

    room = get_object_or_404(Room, pk=room_id)

    if request.method == 'POST':
        form = RoomPriceForm(request.POST, instance=room)
        if form.is_valid():
            form.save(update_fields=['price_per_day'])
            messages.success(request, _('تم تحديث سعر الغرفة بنجاح'))
            return redirect('core:rooms')
    else:
        form = RoomPriceForm(instance=room)

    return render(request, 'core/room_price_form.html', {
        'form': form,
        'room': room,
        'title': _('تعديل سعر الغرفة | Update Room Price'),
    })


@login_required
def room_edit(request, room_id):
    if not request.user.check_permission('change_room'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:rooms')

    room = get_object_or_404(Room, pk=room_id)

    if request.method == 'POST':
        form = RoomCreateForm(request.POST, instance=room)
        if form.is_valid():
            form.save()
            messages.success(request, _('تم تحديث بيانات الغرفة بنجاح'))
            return redirect('core:rooms')
    else:
        form = RoomCreateForm(instance=room)

    return render(request, 'core/room_form.html', {
        'form': form,
        'title': _('تعديل غرفة | Edit Room'),
    })


@login_required
def room_delete(request, room_id):
    if not request.user.check_permission('delete_room'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:rooms')

    room = get_object_or_404(Room, pk=room_id)

    if room.get_active_reservation():
        messages.error(request, _('لا يمكن حذف غرفة مشغولة حالياً'))
        return redirect('core:rooms')

    if request.method == 'POST':
        if room.reservations.exists():
            messages.error(request, _('لا يمكن حذف غرفة لها حجوزات سابقة'))
            return redirect('core:rooms')
        room.delete()
        messages.success(request, _('تم حذف الغرفة بنجاح'))
        return redirect('core:rooms')

    return render(request, 'core/room_delete_confirm.html', {
        'room': room,
        'title': _('حذف غرفة | Delete Room'),
    })


@login_required
def settings_view(request):
    """
    System settings view
    """
    if not request.user.check_permission('view_settings'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')
    
    settings = SystemSettings.load()
    
    if request.method == 'POST':
        if not request.user.check_permission('change_settings'):
            messages.error(request, _('ليس لديك صلاحية لتعديل الإعدادات'))
            return redirect('core:settings')
            
        # Update settings
        settings.centralized_accounting = request.POST.get('centralized_accounting') == 'on'
        settings.centralized_reports = request.POST.get('centralized_reports') == 'on'
        settings.centralized_invoices = request.POST.get('centralized_invoices') == 'on'

        # Handle tax_percentage - convert to Decimal or use default
        tax_percentage = request.POST.get('tax_percentage', '').strip()
        if tax_percentage:
            try:
                settings.tax_percentage = Decimal(tax_percentage)
            except (ValueError, InvalidOperation):
                settings.tax_percentage = Decimal('15.00')
        else:
            settings.tax_percentage = Decimal('15.00')

        settings.default_language = request.POST.get('default_language', 'ar')
        settings.company_name_ar = request.POST.get('company_name_ar', '')
        settings.company_name_en = request.POST.get('company_name_en', '')
        settings.tax_number = request.POST.get('tax_number', '')
        settings.phone = request.POST.get('phone', '')
        settings.email = request.POST.get('email', '')

        # Handle logo upload
        if 'logo' in request.FILES:
            settings.logo = request.FILES['logo']

        # Handle address fields
        settings.address_ar = request.POST.get('address_ar', '')
        settings.address_en = request.POST.get('address_en', '')

        settings.save()

        messages.success(request, _('تم حفظ الإعدادات بنجاح'))
        return redirect('core:settings')
    
    context = {
        'settings': settings,
    }

    return render(request, 'core/settings.html', context)


@login_required
def checkout_and_print_invoice(request, reservation_id):
    """Handle checkout and print invoice.

    If there are unpaid invoices for this reservation, show a confirmation page first
    so the employee is reminded before completing checkout.
    """
    next_url = _get_safe_next_url(request, default=reverse('core:dashboard'))

    reservation = get_object_or_404(
        Reservation.objects.select_related('room', 'guest').prefetch_related('invoices'),
        pk=reservation_id,
    )

    # Get the latest invoice for this reservation (ordering is defined on Invoice)
    invoice = reservation.invoices.first()
    if not invoice:
        messages.error(request, _('لا توجد فاتورة لهذا الحجز'))
        return redirect(next_url)

    unpaid_invoices = reservation.invoices.filter(payment_method=Invoice.PAYMENT_METHOD_UNPAID).order_by(
        '-invoice_date', '-created_at'
    )
    unpaid_total = unpaid_invoices.aggregate(total=Sum('total'))['total'] or Decimal('0.00')

    # If there is unpaid balance, require an explicit POST confirmation with payment method.
    if unpaid_total > 0:
        if request.method == 'POST':
            payment_method = request.POST.get('payment_method')
            if not payment_method:
                messages.error(request, _('يرجى اختيار طريقة الدفع لإتمام العملية | Please select payment method'))
                return render(
                    request,
                    'core/checkout_confirm.html',
                    {
                        'title': _('تأكيد الدفع والخروج | Confirm Payment & Checkout'),
                        'reservation': reservation,
                        'unpaid_invoices': unpaid_invoices,
                        'unpaid_total': unpaid_total,
                        'next_url': next_url,
                    },
                )
            
            # Process payment. 'unpaid' is not allowed for checkout.
            if payment_method in ['cash', 'visa', 'bank_transfer', 'other']:
                today_date = timezone.localdate()
                for inv in unpaid_invoices:
                    inv.payment_method = payment_method
                    # Critical: Update invoice date to TODAY so it appears in today's closing report
                    inv.invoice_date = today_date
                    inv.save(update_fields=['payment_method', 'invoice_date'])
                
                messages.success(request, _('تم سداد الفواتير المعلقة بنجاح | Outstanding invoices paid successfully'))
            else:
                messages.error(request, _('طريقة الدفع غير صحيحة | Invalid payment method'))
                return render(
                    request,
                    'core/checkout_confirm.html',
                    {
                        'title': _('تأكيد الدفع والخروج | Confirm Payment & Checkout'),
                        'reservation': reservation,
                        'unpaid_invoices': unpaid_invoices,
                        'unpaid_total': unpaid_total,
                        'next_url': next_url,
                    },
                )

        else:
            # GET request with unpaid amounts -> Show confirm form
            messages.warning(
                request,
                _(
                    'تنبيه: على هذا النزيل مبالغ غير مسددة. '
                    'يرجى تسوية المبلغ قبل المغادرة. | Warning: Guest has unpaid amounts.'
                ),
            )
            return render(
                request,
                'core/checkout_confirm.html',
                {
                    'title': _('تسوية الحساب وتسجيل الخروج | Settle Account & Checkout'),
                    'reservation': reservation,
                    'unpaid_invoices': unpaid_invoices,
                    'unpaid_total': unpaid_total,
                    'next_url': next_url,
                },
            )

    try:
        # Final check if still unpaid and user didn't explicitly choose "unpaid" 
        # (This block handles the case where unpaid_total was 0, or logic flow above fell through)
        if unpaid_total > 0 and request.method == 'POST':
             # Logic above handles payment. If still unpaid here, it means they chose 'unpaid'.
             pass

        # Update room status to cleaning
        room = reservation.room
        room.status = 'cleaning'
        room.save(update_fields=['status'])

        # Update reservation check-out date/time automatically
        now = timezone.now()
        update_fields = []
        if reservation.check_out is None:
            reservation.check_out = timezone.localdate()
            update_fields.append('check_out')
        if reservation.actual_check_out is None:
            reservation.actual_check_out = now
            update_fields.append('actual_check_out')
        if update_fields:
            reservation.save(update_fields=update_fields)

        messages.success(request, _('تم تسجيل الخروج بنجاح. الغرفة قيد التنظيف'))

        # Redirect to invoice auto-print page and return to `next` after printing.
        auto_print_url = reverse('invoices:auto_print', kwargs={'pk': invoice.id})
        return redirect(f"{auto_print_url}?{urlencode({'next': next_url})}")
    except Exception as e:
        messages.error(request, _('حدث خطأ أثناء تسجيل الخروج: ') + str(e))
        return redirect(next_url)


@login_required
def mark_room_cleaned(request, room_id):
    """
    Mark room as cleaned and available
    Changes room status from 'cleaning' to 'available'
    """
    room = get_object_or_404(Room, pk=room_id)
    next_url = _get_safe_next_url(request, default=reverse('core:rooms'))

    if room.status != 'cleaning':
        messages.error(request, _('الغرفة ليست قيد التنظيف'))
        return redirect(next_url)

    room.status = 'available'
    room.save()

    messages.success(request, _('تم تحديث حالة الغرفة. الغرفة متاحة الآن'))
    return redirect(next_url)

