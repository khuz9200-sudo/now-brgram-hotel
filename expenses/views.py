"""
Views for expenses app
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext as _
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import datetime
from .models import Expense, ExpenseCategory, MunicipalFee, ExpenseEditLog
from .forms import ExpenseForm


@login_required
def expenses_list(request):
    """
    List all expenses
    """
    if not request.user.check_permission('view_expense'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')
    
    expenses = Expense.objects.select_related(
        'category', 'created_by'
    ).order_by('-expense_date')

    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    has_filters = any([start_date, end_date])

    if not has_filters:
        today = timezone.localdate()
        start_date = today.replace(day=1).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')
        expenses = expenses.filter(expense_date__gte=start_date, expense_date__lte=end_date)
    else:
        if start_date:
            expenses = expenses.filter(expense_date__gte=start_date)
        if end_date:
            expenses = expenses.filter(expense_date__lte=end_date)

    paginator = Paginator(expenses, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'expenses': page_obj,
        'page_obj': page_obj,
        'is_paginated': True,
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, 'expenses/list.html', context)


@login_required
def expense_create(request):
    """
    Create a new expense
    """
    if not request.user.check_permission('add_expense'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    if request.method == 'POST':
        form = ExpenseForm(request.POST, request.FILES)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.created_by = request.user
            expense.save()
            messages.success(request, _('تم إضافة المصروف بنجاح'))
            return redirect('expenses:list')
    else:
        form = ExpenseForm()

    context = {
        'form': form,
        'title': _('إضافة مصروف جديد'),
    }

    return render(request, 'expenses/form.html', context)


@login_required
def expense_edit(request, pk):
    """
    Edit an existing expense
    """
    if not request.user.check_permission('change_expense'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    expense = get_object_or_404(Expense, pk=pk)

    if request.method == 'POST':
        form = ExpenseForm(request.POST, request.FILES, instance=expense)
        if form.is_valid():
            # Capture old values for edit log
            old_values = {
                'category': expense.category,
                'description': expense.description,
                'amount': expense.amount,
                'payment_method': expense.payment_method,
                'expense_date': expense.expense_date,
                'notes': expense.notes,
            }

            expense = form.save()
            from django.utils import timezone

            expense.modified_by = request.user
            expense.modified_at = timezone.now()
            expense.save(update_fields=['modified_by', 'modified_at'])

            changes = []
            def fmt(value):
                if value is None or value == '':
                    return '-'
                if hasattr(value, 'strftime'):
                    return value.strftime('%Y-%m-%d')
                return str(value)

            if old_values['category'] != expense.category:
                changes.append(f"تم تعديل الفئة: {fmt(old_values['category'])} → {fmt(expense.category)}")
            if old_values['description'] != expense.description:
                changes.append("تم تعديل الوصف")
            if old_values['amount'] != expense.amount:
                changes.append(f"تم تعديل المبلغ: {fmt(old_values['amount'])} → {fmt(expense.amount)}")
            if old_values['payment_method'] != expense.payment_method:
                changes.append(f"تم تعديل طريقة الدفع: {fmt(old_values['payment_method'])} → {fmt(expense.payment_method)}")
            if old_values['expense_date'] != expense.expense_date:
                changes.append(f"تم تعديل التاريخ: {fmt(old_values['expense_date'])} → {fmt(expense.expense_date)}")
            if old_values['notes'] != expense.notes:
                changes.append("تم تعديل الملاحظات")

            ExpenseEditLog.objects.create(
                expense=expense,
                edited_by=request.user,
                note=' | '.join(changes) if changes else _('تم تعديل المصروف')
            )

            messages.success(request, _('تم تحديث المصروف بنجاح'))
            return redirect('expenses:list')
    else:
        form = ExpenseForm(instance=expense)

    context = {
        'form': form,
        'expense': expense,
        'title': _('تعديل المصروف'),
    }

    return render(request, 'expenses/form.html', context)


@login_required
def expense_delete(request, pk):
    """
    Delete an expense
    """
    if not request.user.check_permission('delete_expense'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    expense = get_object_or_404(Expense, pk=pk)

    if request.method == 'POST':
        expense.delete()
        messages.success(request, _('تم حذف المصروف بنجاح'))
        return redirect('expenses:list')

    context = {
        'expense': expense,
    }

    return render(request, 'expenses/delete_confirm.html', context)

