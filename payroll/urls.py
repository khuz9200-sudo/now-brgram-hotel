from django.urls import path
from . import views

app_name = 'payroll'

urlpatterns = [
    path('', views.payroll_dashboard, name='dashboard'),
    path('employees/', views.employee_list, name='employee_list'),
    path('employees/<int:pk>/', views.employee_detail, name='employee_detail'),
    path('salaries/', views.salary_list, name='salary_list'),
    path('salaries/<int:pk>/', views.salary_detail, name='salary_detail'),
]

