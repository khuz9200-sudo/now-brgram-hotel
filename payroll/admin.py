from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Employee, Salary, Deduction


class DeductionInline(admin.TabularInline):
    model = Deduction
    extra = 1
    fields = ['deduction_type', 'amount', 'description']


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['get_full_name', 'position', 'bank_account_number', 'base_salary', 'is_active']
    list_filter = ['is_active', 'hire_date']
    search_fields = ['user__first_name', 'user__last_name', 'bank_account_number']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        (_('معلومات المستخدم / User Information'), {
            'fields': ('user',)
        }),
        (_('معلومات الراتب / Salary Information'), {
            'fields': ('base_salary', 'position', 'hire_date')
        }),
        (_('معلومات البنك / Bank Information'), {
            'fields': ('bank_account_number', 'bank_name')
        }),
        (_('الحالة / Status'), {
            'fields': ('is_active',)
        }),
        (_('التواريخ / Dates'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = _('الاسم / Name')


@admin.register(Salary)
class SalaryAdmin(admin.ModelAdmin):
    list_display = ['get_employee_name', 'month', 'base_amount', 'bonus', 'total_deductions', 'net_salary', 'is_paid']
    list_filter = ['is_paid', 'month', 'employee']
    search_fields = ['employee__user__first_name', 'employee__user__last_name']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [DeductionInline]
    
    fieldsets = (
        (_('معلومات الموظف / Employee Information'), {
            'fields': ('employee', 'month')
        }),
        (_('تفاصيل الراتب / Salary Details'), {
            'fields': ('base_amount', 'bonus', 'total_deductions', 'net_salary')
        }),
        (_('الدفع / Payment'), {
            'fields': ('is_paid', 'payment_date')
        }),
        (_('ملاحظات / Notes'), {
            'fields': ('notes',)
        }),
        (_('التواريخ / Dates'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_employee_name(self, obj):
        return obj.employee.user.get_full_name()
    get_employee_name.short_description = _('الموظف / Employee')


@admin.register(Deduction)
class DeductionAdmin(admin.ModelAdmin):
    list_display = ['get_employee_name', 'get_month', 'deduction_type', 'amount']
    list_filter = ['deduction_type', 'salary__month']
    search_fields = ['salary__employee__user__first_name', 'salary__employee__user__last_name']
    readonly_fields = ['created_at']
    
    def get_employee_name(self, obj):
        return obj.salary.employee.user.get_full_name()
    get_employee_name.short_description = _('الموظف / Employee')
    
    def get_month(self, obj):
        return obj.salary.month
    get_month.short_description = _('الشهر / Month')

