from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext as _
from django.db.models import Sum, Q
from .models import Employee, Salary, Deduction
from .forms import EmployeeForm, SalaryForm, DeductionForm


def admin_required(view_func):
    """Decorator to check if user is admin"""
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'admin':
            messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
            return redirect('core:dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


@login_required
@admin_required
def payroll_dashboard(request):
    """Payroll dashboard"""
    employees = Employee.objects.filter(is_active=True)
    total_employees = employees.count()
    total_salaries = Salary.objects.aggregate(Sum('net_salary'))['net_salary__sum'] or 0
    unpaid_salaries = Salary.objects.filter(is_paid=False).aggregate(Sum('net_salary'))['net_salary__sum'] or 0
    
    context = {
        'total_employees': total_employees,
        'total_salaries': total_salaries,
        'unpaid_salaries': unpaid_salaries,
        'employees': employees,
    }
    return render(request, 'payroll/dashboard.html', context)


@login_required
@admin_required
def employee_list(request):
    """List all employees"""
    employees = Employee.objects.all()
    context = {'employees': employees}
    return render(request, 'payroll/employee_list.html', context)


@login_required
@admin_required
def employee_detail(request, pk):
    """Employee detail view"""
    employee = get_object_or_404(Employee, pk=pk)
    salaries = employee.salaries.all()
    context = {
        'employee': employee,
        'salaries': salaries,
    }
    return render(request, 'payroll/employee_detail.html', context)


@login_required
@admin_required
def salary_list(request):
    """List all salaries"""
    salaries = Salary.objects.select_related('employee').all()
    context = {'salaries': salaries}
    return render(request, 'payroll/salary_list.html', context)


@login_required
@admin_required
def salary_detail(request, pk):
    """Salary detail view"""
    salary = get_object_or_404(Salary, pk=pk)
    deductions = salary.deductions.all()
    context = {
        'salary': salary,
        'deductions': deductions,
    }
    return render(request, 'payroll/salary_detail.html', context)

