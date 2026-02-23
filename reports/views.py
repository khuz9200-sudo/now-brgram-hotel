"""
Views for reports app
"""
from django.shortcuts import render, redirect
from django.http import HttpResponse
import csv
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext as _
from django.db.models import Sum, Count
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal
from reservations.models import Reservation
from invoices.models import Invoice, InvoiceEditLog, Payment
from expenses.models import Expense, ExpenseEditLog
from reservations.models import ReservationEditLog
from guests.models import Guest


@login_required
def reports_index(request):
    """
    Reports index page
    """
    if not request.user.check_permission('view_reports'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')
    
    return render(request, 'reports/index.html')


@login_required
def financial_report(request):
    """
    Financial report
    """
    if not request.user.check_permission('view_reports'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')
    
    # Get date range from request
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    hotel_choice = request.GET.get('hotel')
    
    if not start_date or not end_date:
        # Default to current month
        today = timezone.now().date()
        start_date = today.replace(day=1)
        end_date = today
    else:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    

    # Get revenue (calculated from Actual Payments for accuracy)
    payments_query = Payment.objects.filter(
        payment_date__gte=start_date,
        payment_date__lte=end_date
    )

    if hotel_choice in ['hotel1', 'hotel2']:
        payments_query = payments_query.filter(invoice__hotel_choice=hotel_choice)
    
    # Get expenses
    expenses_query = Expense.objects.filter(
        expense_date__gte=start_date,
        expense_date__lte=end_date
    )
    
    total_revenue = payments_query.aggregate(total=Sum('amount'))['total'] or 0
    total_expenses = expenses_query.aggregate(total=Sum('amount'))['total'] or 0
    net_profit = total_revenue - total_expenses
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'total_revenue': total_revenue,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
        'selected_hotel_choice': hotel_choice,
    }
    
    return render(request, 'reports/financial.html', context)


def _get_date_range(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    if not start_date or not end_date:
        today = timezone.now().date()
        return today.replace(day=1), today

    return (
        datetime.strptime(start_date, '%Y-%m-%d').date(),
        datetime.strptime(end_date, '%Y-%m-%d').date(),
    )


@login_required
def income_statement_report(request):
    """
    Income Statement report
    """
    if not request.user.check_permission('view_reports'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    start_date, end_date = _get_date_range(request)
    hotel_choice = request.GET.get('hotel')


    payments_query = Payment.objects.filter(
        payment_date__gte=start_date,
        payment_date__lte=end_date
    )

    if hotel_choice in ['hotel1', 'hotel2']:
        payments_query = payments_query.filter(invoice__hotel_choice=hotel_choice)

    expenses_query = Expense.objects.filter(
        expense_date__gte=start_date,
        expense_date__lte=end_date
    )

    total_revenue = payments_query.aggregate(total=Sum('amount'))['total'] or 0
    total_expenses = expenses_query.aggregate(total=Sum('amount'))['total'] or 0
    net_profit = total_revenue - total_expenses

    context = {
        'start_date': start_date,
        'end_date': end_date,
        'total_revenue': total_revenue,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
        'selected_hotel_choice': hotel_choice,
    }

    return render(request, 'reports/income_statement.html', context)


@login_required
def balance_sheet_report(request):
    """
    Balance Sheet report (simplified)
    """
    if not request.user.check_permission('view_reports'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    start_date, end_date = _get_date_range(request)
    hotel_choice = request.GET.get('hotel')


    payments_query = Payment.objects.filter(
        payment_date__gte=start_date,
        payment_date__lte=end_date
    )

    if hotel_choice in ['hotel1', 'hotel2']:
        payments_query = payments_query.filter(invoice__hotel_choice=hotel_choice)

    expenses_query = Expense.objects.filter(
        expense_date__gte=start_date,
        expense_date__lte=end_date
    )

    total_revenue = payments_query.aggregate(total=Sum('amount'))['total'] or 0
    total_expenses = expenses_query.aggregate(total=Sum('amount'))['total'] or 0

    assets = total_revenue - total_expenses
    liabilities = 0
    equity = assets - liabilities

    context = {
        'start_date': start_date,
        'end_date': end_date,
        'assets': assets,
        'liabilities': liabilities,
        'equity': equity,
        'selected_hotel_choice': hotel_choice,
    }

    return render(request, 'reports/balance_sheet.html', context)


@login_required
def guest_statement_report(request):
    """
    Guest statement report (per guest or totals for all guests)
    """
    if not request.user.check_permission('view_reports'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    start_date, end_date = _get_date_range(request)
    guest_id = request.GET.get('guest')
    hotel_choice = request.GET.get('hotel')

    invoices = Invoice.objects.select_related('reservation__guest').filter(
        invoice_date__gte=start_date,
        invoice_date__lte=end_date
    )

    if hotel_choice in ['hotel1', 'hotel2']:
        invoices = invoices.filter(hotel_choice=hotel_choice)

    guest_totals = []
    guest_invoices = []
    selected_guest = None

    if guest_id:
        invoices = invoices.filter(reservation__guest_id=guest_id)
        guest_invoices = invoices.order_by('-invoice_date')
        selected_guest = Guest.objects.filter(pk=guest_id).first()
    else:
        guest_totals = invoices.values(
            'reservation__guest_id',
            'reservation__guest__name_ar',
            'reservation__guest__name_en'
        ).annotate(total=Sum('total')).order_by('-total')

    guests = Guest.objects.all().order_by('name_ar')

    context = {
        'start_date': start_date,
        'end_date': end_date,
        'guests': guests,
        'selected_guest': selected_guest,
        'guest_totals': guest_totals,
        'guest_invoices': guest_invoices,
        'selected_guest_id': str(guest_id) if guest_id else '',
        'selected_hotel_choice': hotel_choice,
    }

    return render(request, 'reports/guest_statement.html', context)


@login_required
def edits_report(request):
    """
    Unified edits report for invoices, reservations, and expenses
    """
    if not request.user.check_permission('view_reports'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    type_filter = request.GET.get('type', '').strip()
    q = request.GET.get('q', '').strip()
    user_filter = request.GET.get('user', '').strip()
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()
    export = request.GET.get('export', '').strip()

    invoice_logs = InvoiceEditLog.objects.select_related('invoice', 'edited_by')
    reservation_logs = ReservationEditLog.objects.select_related('reservation', 'edited_by')
    expense_logs = ExpenseEditLog.objects.select_related('expense', 'edited_by')

    if start_date:
        invoice_logs = invoice_logs.filter(edited_at__date__gte=start_date)
        reservation_logs = reservation_logs.filter(edited_at__date__gte=start_date)
        expense_logs = expense_logs.filter(edited_at__date__gte=start_date)
    if end_date:
        invoice_logs = invoice_logs.filter(edited_at__date__lte=end_date)
        reservation_logs = reservation_logs.filter(edited_at__date__lte=end_date)
        expense_logs = expense_logs.filter(edited_at__date__lte=end_date)

    entries = []
    for log in invoice_logs:
        entries.append({
            'type': _('فاتورة'),
            'ref': log.invoice.invoice_number,
            'date': log.edited_at,
            'user': log.edited_by,
            'note': log.note,
            'link': ('invoices:detail', log.invoice.pk),
        })
    for log in reservation_logs:
        entries.append({
            'type': _('حجز'),
            'ref': str(log.reservation.pk),
            'date': log.edited_at,
            'user': log.edited_by,
            'note': log.note,
            'link': ('reservations:detail', log.reservation.pk),
        })
    for log in expense_logs:
        entries.append({
            'type': _('مصروف'),
            'ref': str(log.expense.pk),
            'date': log.edited_at,
            'user': log.edited_by,
            'note': log.note,
            'link': ('expenses:edit', log.expense.pk),
        })

    entries.sort(key=lambda x: x['date'], reverse=True)

    if type_filter:
        entries = [e for e in entries if e['type'] == type_filter]
    if user_filter:
        entries = [e for e in entries if e['user'] and user_filter.lower() in str(e['user']).lower()]
    if q:
        entries = [e for e in entries if q.lower() in (e['note'] or '').lower() or q.lower() in str(e['ref']).lower()]

    if export == 'csv':
        if not request.user.check_permission('export_reports'):
            messages.error(request, _('ليس لديك صلاحية لتصدير التقارير'))
            return redirect('reports:edits')
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="edits_report.csv"'
        writer = csv.writer(response)
        writer.writerow([_('النوع'), _('المرجع'), _('التاريخ'), _('المستخدم'), _('تفاصيل التعديل')])
        for e in entries:
            writer.writerow([
                e['type'],
                e['ref'],
                e['date'].strftime('%Y-%m-%d %H:%M'),
                e['user'] or '-',
                e['note'] or '-'
            ])
        return response

    context = {
        'entries': entries,
        'type_filter': type_filter,
        'q': q,
        'user_filter': user_filter,
        'start_date': start_date,
        'end_date': end_date,
    }

    return render(request, 'reports/edits.html', context)


@login_required
def daily_closing_report(request):
    """
    Daily Closing Report (End of Shift)
    """
    if not request.user.check_permission('view_reports'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    # Default to today (Local Time)
    today = timezone.localtime(timezone.now()).date()
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')

    # Legacy 'date' param support
    single_date_str = request.GET.get('date')

    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        except ValueError:
            start_date = today
    elif single_date_str:
        try:
            start_date = datetime.strptime(single_date_str, '%Y-%m-%d').date()
        except ValueError:
            start_date = today
    else:
        start_date = today

    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            end_date = today
    elif single_date_str:
         try:
            end_date = datetime.strptime(single_date_str, '%Y-%m-%d').date()
         except ValueError:
            end_date = today
    else:
        end_date = today

    # Filter Data
    invoices = Invoice.objects.filter(invoice_date__range=[start_date, end_date]).select_related('reservation', 'reservation__guest').order_by('-id')
    expenses = Expense.objects.filter(expense_date__range=[start_date, end_date]).order_by('-id')
    
    # Get payments for the date range (for accurate revenue including renewals)
    payments = Payment.objects.filter(
        payment_date__range=[start_date, end_date]
    ).select_related('invoice', 'invoice__reservation', 'invoice__reservation__guest', 'invoice__reservation__room')

    # Revenue breakdown - Based on ACTUAL PAYMENTS for accuracy
    total_revenue = payments.aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')

    cash_revenue = payments.filter(payment_method='cash').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
    visa_revenue = payments.filter(payment_method='visa').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
    bank_revenue = payments.filter(payment_method='bank_transfer').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')

    # Expenses breakdown
    total_expenses = expenses.aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
    cash_expenses = expenses.filter(payment_method='cash').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')

    # Net Cash in Box calculation
    net_cash_box = cash_revenue - cash_expenses

    context = {
        'start_date': start_date,
        'end_date': end_date,
        'invoices': invoices,
        'payments': payments,
        'expenses': expenses,
        'total_revenue': total_revenue,
        'cash_revenue': cash_revenue,
        'visa_revenue': visa_revenue,
        'bank_revenue': bank_revenue,
        'total_expenses': total_expenses,
        'cash_expenses': cash_expenses,
        'net_cash_box': net_cash_box,
    }

    return render(request, 'reports/daily_closing.html', context)


@login_required
def tax_report(request):
    """
    Municipal Tax Report - Shows all invoices with municipal tax (5%) calculation
    """
    if not request.user.check_permission('view_reports'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    start_date, end_date = _get_date_range(request)
    hotel_choice = request.GET.get('hotel')

    # Get all invoices with related data
    invoices = Invoice.objects.select_related(
        'reservation__guest',
        'reservation__room'
    ).filter(
        invoice_date__gte=start_date,
        invoice_date__lte=end_date
    )

    if hotel_choice in ['hotel1', 'hotel2']:
        invoices = invoices.filter(hotel_choice=hotel_choice)

    # Convert to list and sort by numeric part of invoice_number
    invoices_list = list(invoices)
    invoices_list.sort(key=lambda x: int(x.invoice_number.split('-')[-1]))

    # Calculate tax data for each invoice
    tax_rate = Decimal('5.00')  # 5% municipal tax
    invoice_data = []
    total_subtotal = Decimal('0.00')
    total_tax = Decimal('0.00')
    total_amount = Decimal('0.00')

    for invoice in invoices_list:
        if not hasattr(invoice, 'reservation') or not invoice.reservation:
            continue

        guest = invoice.reservation.guest
        room = invoice.reservation.room

        # Calculate municipal tax (5%)
        municipal_tax = invoice.subtotal * (tax_rate / 100)

        if room:
            room_number = room.room_number
        else:
            room_number = '-'

        if guest:
            guest_name = guest.name_ar
        else:
            guest_name = _('غير معروف')

        municipal_tax = invoice.subtotal * (tax_rate / 100)

        invoice_data.append({
            'invoice_number': invoice.invoice_number,
            'invoice': invoice,
            'guest_name': guest_name,
            'room_number': room_number,
            'check_in_date': invoice.reservation.check_in.date() if invoice.reservation.check_in else None,
            'subtotal': invoice.subtotal,
            'municipal_tax': municipal_tax,
            'total_with_tax': invoice.subtotal + municipal_tax,
        })

        total_subtotal += invoice.subtotal
        total_tax += municipal_tax
        total_amount += invoice.subtotal + municipal_tax

    context = {
        'start_date': start_date,
        'end_date': end_date,
        'invoice_data': invoice_data,
        'total_subtotal': total_subtotal,
        'total_tax': total_tax,
        'total_amount': total_amount,
        'selected_hotel_choice': hotel_choice,
    }

    return render(request, 'reports/tax_report.html', context)



