"""
URLs for core app
"""
from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('rooms/', views.rooms_list, name='rooms'),
    path('rooms/add/', views.room_create, name='room_add'),
    path('rooms/<int:room_id>/edit/', views.room_edit, name='room_edit'),
    path('rooms/<int:room_id>/price/', views.room_update_price, name='room_price'),
    path('rooms/<int:room_id>/delete/', views.room_delete, name='room_delete'),
    path('settings/', views.settings_view, name='settings'),
    path('checkout/<int:reservation_id>/', views.checkout_and_print_invoice, name='checkout'),
    path('room/<int:room_id>/cleaned/', views.mark_room_cleaned, name='mark_cleaned'),
]

