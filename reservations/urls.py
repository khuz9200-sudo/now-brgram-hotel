"""
URLs for reservations app
"""
from django.urls import path
from . import views

app_name = 'reservations'

urlpatterns = [
    path('', views.reservations_list, name='list'),
    path('create/', views.reservation_create, name='create'),
    path('scan/import/', views.scan_import_guest, name='scan_import_guest'),
    path('scan/image/', views.scan_latest_image, name='scan_latest_image'),
    path('<int:pk>/', views.reservation_detail, name='detail'),
    path('<int:pk>/renew/', views.reservation_renew, name='renew'),
    path('<int:pk>/late-charge/', views.reservation_late_charge, name='late_charge'),
    path('<int:pk>/edit/', views.reservation_edit, name='edit'),
    path('<int:pk>/change-room/', views.reservation_change_room, name='change_room'),
    path('<int:pk>/delete/', views.reservation_delete, name='delete'),
]

