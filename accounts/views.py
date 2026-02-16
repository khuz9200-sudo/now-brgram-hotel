"""
Views for accounts app
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import ensure_csrf_cookie
from django.contrib import messages
from django.utils.translation import gettext as _
from django.http import JsonResponse
from .models import User

PERMISSION_LABELS = [
    # Dashboard
    ('view_dashboard', _('لوحة التحكم | Dashboard')),
    
    # Guests
    ('view_guest', _('عرض النزلاء | View Guests')),
    ('add_guest', _('إضافة نزيل | Add Guest')),
    ('change_guest', _('تعديل نزيل | Edit Guest')),
    ('delete_guest', _('حذف نزيل | Delete Guest')),
    
    # Rooms
    ('view_room', _('عرض الغرف | View Rooms')),
    ('add_room', _('إضافة غرفة | Add Room')),
    ('change_room', _('تعديل غرفة | Edit Room')),
    ('delete_room', _('حذف غرفة | Delete Room')),
    
    # Reservations
    ('view_reservation', _('عرض الحجوزات | View Reservations')),
    ('add_reservation', _('إضافة حجز | Add Reservation')),
    ('change_reservation', _('تعديل حجز | Edit Reservation')),
    ('delete_reservation', _('حذف حجز | Delete Reservation')),
    
    # Invoices
    ('view_invoice', _('عرض الفواتير | View Invoices')),
    ('add_invoice', _('إضافة فاتورة | Add Invoice')),
    ('change_invoice', _('تعديل فاتورة | Edit Invoice')),
    ('delete_invoice', _('حذف فاتورة | Delete Invoice')),
    
    # Expenses
    ('view_expense', _('عرض المصاريف | View Expenses')),
    ('add_expense', _('إضافة مصروف | Add Expense')),
    ('change_expense', _('تعديل مصروف | Edit Expense')),
    ('delete_expense', _('حذف مصروف | Delete Expense')),
    
    # Reports
    ('view_reports', _('عرض التقارير | View Reports')),
    ('print_reports', _('طباعة التقارير | Print Reports')),
    ('export_reports', _('تصدير التقارير | Export Reports')),
    
    # Settings
    ('view_settings', _('عرض الإعدادات | View Settings')),
    ('change_settings', _('تعديل الإعدادات | Change Settings')),
    ('delete_data', _('حذف البيانات | Delete Data')),
    ('export_data', _('تصدير البيانات | Export Data')),

    # Users
    ('view_user', _('عرض المستخدمين | View Users')),
    ('add_user', _('إضافة مستخدم | Add User')),
    ('change_user', _('تعديل مستخدم | Edit User')),
    ('delete_user', _('حذف مستخدم | Delete User')),

    # Templates (Optional - keep generic or specific)
    ('open_invoice_template', _('قالب الفاتورة | Invoice Template')),
    ('open_reservation_template', _('قالب الحجوزات | Reservation Template')),
    ('open_guest_template', _('قالب النزلاء | Guest Template')),
    ('open_expense_template', _('قالب المصاريف | Expense Template')),
    ('open_report_template', _('قالب التقارير | Report Template')),
]


@ensure_csrf_cookie
def login_view(request):
    """
    Login view
    """
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Write to a specific debug file to bypass any stdout capturing issues
        with open('login_debug.txt', 'a', encoding='utf-8') as f:
            import datetime
            f.write(f"\n--- {datetime.datetime.now()} ---\n")
            f.write(f"Login attempt for username='{username}'\n")
            f.write(f"IP: {request.META.get('REMOTE_ADDR')}\n")
        
        user = authenticate(request, username=username, password=password)
        
        with open('login_debug.txt', 'a', encoding='utf-8') as f:
            f.write(f"Auth result: {user}\n")
        
        if user is not None:
            login(request, user)
            messages.success(request, _('تم تسجيل الدخول بنجاح'))
            return redirect('core:dashboard')
        else:
            messages.error(request, _('اسم المستخدم أو كلمة المرور غير صحيحة'))
    
    return render(request, 'accounts/login.html')


@login_required
def logout_view(request):
    """
    Logout view
    """
    logout(request)
    messages.success(request, _('تم تسجيل الخروج بنجاح'))
    return redirect('accounts:login')


@login_required
def profile_view(request):
    """
    User profile view
    """
    return render(request, 'accounts/profile.html', {
        'user': request.user
    })


@ensure_csrf_cookie
@login_required
def users_list(request):
    """
    List all users (admin only)
    """
    if not request.user.check_permission('view_user'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')
    
    users = User.objects.all()
    
    return render(request, 'accounts/users_list.html', {
        'users': users,
        'permission_labels': PERMISSION_LABELS,
    })


@login_required
def user_create(request):
    if not request.user.check_permission('add_user'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    if request.method != 'POST':
        return redirect('accounts:users')

    username = (request.POST.get('username') or '').strip()
    email = (request.POST.get('email') or '').strip()
    password = request.POST.get('password') or ''
    role = request.POST.get('role') or 'employee'
    phone = (request.POST.get('phone') or '').strip()

    if not username or not password:
        messages.error(request, _('يرجى إدخال اسم المستخدم وكلمة المرور'))
        return redirect('accounts:users')

    if User.objects.filter(username=username).exists():
        messages.error(request, _('اسم المستخدم مستخدم بالفعل'))
        return redirect('accounts:users')

    user = User(username=username, email=email, role=role, phone=phone)
    if role == 'admin':
        user.is_staff = True
        user.is_superuser = True
    user.set_password(password)
    user.save()
    messages.success(request, _('تم إضافة المستخدم بنجاح'))
    return redirect('accounts:users')


@login_required
def user_delete(request, user_id):
    if not request.user.check_permission('delete_user'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    if request.method != 'POST':
        return redirect('accounts:users')

    user = get_object_or_404(User, pk=user_id)
    if user == request.user:
        messages.error(request, _('لا يمكن حذف المستخدم الحالي'))
        return redirect('accounts:users')

    user.delete()
    messages.success(request, _('تم حذف المستخدم بنجاح'))
    return redirect('accounts:users')


@login_required
def user_reset_password(request, user_id):
    if not request.user.check_permission('change_user'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    if request.method != 'POST':
        return redirect('accounts:users')

    new_password = request.POST.get('new_password') or ''
    if not new_password:
        messages.error(request, _('يرجى إدخال كلمة المرور الجديدة'))
        return redirect('accounts:users')

    user = get_object_or_404(User, pk=user_id)
    user.set_password(new_password)
    user.save(update_fields=['password'])
    messages.success(request, _('تم تغيير كلمة المرور بنجاح'))
    return redirect('accounts:users')


@login_required
def user_update_permissions(request, user_id):
    if not request.user.check_permission('change_user'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    if request.method != 'POST':
        return redirect('accounts:users')

    user = get_object_or_404(User, pk=user_id)

    permissions = {}
    for key, _label in PERMISSION_LABELS:
        permissions[key] = (request.POST.get(key) == 'on')

    if user.role == 'admin':
        permissions = user.get_default_permissions()

    user.permissions = permissions
    user.save(update_fields=['permissions'])
    
    # Check if it's an AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'message': _('تم تحديث الصلاحيات بنجاح')})
    
    messages.success(request, _('تم تحديث الصلاحيات بنجاح'))
    return redirect('accounts:users')




@login_required
def user_update(request, user_id):
    if not request.user.check_permission('change_user'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    if request.method != 'POST':
        return redirect('accounts:users')

    user = get_object_or_404(User, pk=user_id)

    username = (request.POST.get('username') or '').strip()
    email = (request.POST.get('email') or '').strip()
    first_name = (request.POST.get('first_name') or '').strip()
    last_name = (request.POST.get('last_name') or '').strip()
    role = request.POST.get('role') or user.role
    phone = (request.POST.get('phone') or '').strip()
    is_active = request.POST.get('is_active') == 'on'

    if not username:
        messages.error(request, _('يرجى إدخال اسم المستخدم'))
        return redirect('accounts:users')

    if User.objects.exclude(pk=user.pk).filter(username=username).exists():
        messages.error(request, _('اسم المستخدم مستخدم بالفعل'))
        return redirect('accounts:users')

    user.username = username
    user.email = email
    user.first_name = first_name
    user.last_name = last_name
    user.role = role
    user.phone = phone
    user.is_active = is_active

    if role == 'admin':
        user.is_staff = True
        user.is_superuser = True
    else:
        user.is_staff = False
        user.is_superuser = False

    user.save()
    messages.success(request, _('تم تحديث بيانات المستخدم بنجاح'))
    return redirect('accounts:users')

