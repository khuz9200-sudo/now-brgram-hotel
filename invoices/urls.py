"""
URLs for invoices app
"""
from django.urls import path
from . import views

app_name = 'invoices'

urlpatterns = [
    path('', views.invoices_list, name='list'),
    path('<int:pk>/', views.invoice_detail, name='detail'),
    path('<int:pk>/add-item/', views.invoice_add_item, name='add_item'),
    path('<int:pk>/settle/', views.invoice_settle, name='settle'),
    path('<int:pk>/professional/', views.invoice_professional, name='professional'),
    path('<int:pk>/pdf/', views.invoice_pdf, name='pdf'),
    path('<int:pk>/auto-print/', views.invoice_auto_print, name='auto_print'),
    path('<int:pk>/receipt/', views.invoice_receipt_print, name='receipt_print'),
]

