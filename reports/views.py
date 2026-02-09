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
from reservations.models import Reservation
from invoices.models import Invoice, InvoiceEditLog
from expenses.models import Expense, ExpenseEditLog
from reservations.models import ReservationEditLog
from core.models import Building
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
    building_id = request.GET.get('building')
    hotel_choice = request.GET.get('hotel')
    
    if not start_date or not end_date:
        # Default to current month
        today = timezone.now().date()
        start_date = today.replace(day=1)
        end_date = today
    else:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    

    # Get revenue (exclude unpaid invoices from revenue totals)
    revenue_query = Invoice.objects.filter(
        invoice_date__gte=start_date,
        invoice_date__lte=end_date
    ).exclude(payment_method=Invoice.PAYMENT_METHOD_UNPAID)

    if hotel_choice in ['hotel1', 'hotel2']:
        revenue_query = revenue_query.filter(hotel_choice=hotel_choice)
    
    # Get expenses
    expenses_query = Expense.objects.filter(
        expense_date__gte=start_date,
        expense_date__lte=end_date
    )
    
    # Filter by building if specified
    if building_id:
        revenue_query = revenue_query.filter(reservation__room__building_id=building_id)
        expenses_query = expenses_query.filter(building_id=building_id)
    
    total_revenue = revenue_query.aggregate(total=Sum('total'))['total'] or 0
    total_expenses = expenses_query.aggregate(total=Sum('amount'))['total'] or 0
    net_profit = total_revenue - total_expenses
    
    buildings = Building.objects.filter(is_active=True)
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'total_revenue': total_revenue,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
        'buildings': buildings,
        'selected_building': building_id,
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
    building_id = request.GET.get('building')
    hotel_choice = request.GET.get('hotel')


    revenue_query = Invoice.objects.filter(
        invoice_date__gte=start_date,
        invoice_date__lte=end_date
    ).exclude(payment_method=Invoice.PAYMENT_METHOD_UNPAID)

    if hotel_choice in ['hotel1', 'hotel2']:
        revenue_query = revenue_query.filter(hotel_choice=hotel_choice)

    expenses_query = Expense.objects.filter(
        expense_date__gte=start_date,
        expense_date__lte=end_date
    )

    if building_id:
        revenue_query = revenue_query.filter(reservation__room__building_id=building_id)
        expenses_query = expenses_query.filter(building_id=building_id)

    total_revenue = revenue_query.aggregate(total=Sum('total'))['total'] or 0
    total_expenses = expenses_query.aggregate(total=Sum('amount'))['total'] or 0
    net_profit = total_revenue - total_expenses

    buildings = Building.objects.filter(is_active=True)

    context = {
        'start_date': start_date,
        'end_date': end_date,
        'total_revenue': total_revenue,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
        'buildings': buildings,
        'selected_building': building_id,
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
    building_id = request.GET.get('building')
    hotel_choice = request.GET.get('hotel')


    revenue_query = Invoice.objects.filter(
        invoice_date__gte=start_date,
        invoice_date__lte=end_date
    ).exclude(payment_method=Invoice.PAYMENT_METHOD_UNPAID)

    if hotel_choice in ['hotel1', 'hotel2']:
        revenue_query = revenue_query.filter(hotel_choice=hotel_choice)

    expenses_query = Expense.objects.filter(
        expense_date__gte=start_date,
        expense_date__lte=end_date
    )

    if building_id:
        revenue_query = revenue_query.filter(reservation__room__building_id=building_id)
        expenses_query = expenses_query.filter(building_id=building_id)

    total_revenue = revenue_query.aggregate(total=Sum('total'))['total'] or 0
    total_expenses = expenses_query.aggregate(total=Sum('amount'))['total'] or 0

    assets = total_revenue - total_expenses
    liabilities = 0
    equity = assets - liabilities

    buildings = Building.objects.filter(is_active=True)

    context = {
        'start_date': start_date,
        'end_date': end_date,
        'assets': assets,
        'liabilities': liabilities,
        'equity': equity,
        'buildings': buildings,
        'selected_building': building_id,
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

