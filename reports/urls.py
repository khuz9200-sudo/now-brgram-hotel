"""
URLs for reports app
"""
from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.reports_index, name='index'),
    path('financial/', views.financial_report, name='financial'),
    path('income-statement/', views.income_statement_report, name='income_statement'),
    path('balance-sheet/', views.balance_sheet_report, name='balance_sheet'),
    path('guests-statement/', views.guest_statement_report, name='guests_statement'),
    path('edits/', views.edits_report, name='edits'),
    path('daily-closing/', views.daily_closing_report, name='daily_closing'),
    path('tax/', views.tax_report, name='tax'),
]

