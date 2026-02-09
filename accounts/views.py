"""
Views for accounts app
"""
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext as _
from .models import User


def login_view(request):
    """
    Login view
    """
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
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


@login_required
def users_list(request):
    """
    List all users (admin only)
    """
    if not request.user.check_permission('manage_users'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')
    
    users = User.objects.all()
    
    return render(request, 'accounts/users_list.html', {
        'users': users
    })

