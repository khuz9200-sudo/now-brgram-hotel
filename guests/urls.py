"""
URLs for guests app
"""
from django.urls import path
from . import views

app_name = 'guests'

urlpatterns = [
    path('', views.guests_list, name='list'),
    path('create/', views.guest_create, name='create'),
    path('<int:pk>/', views.guest_detail, name='detail'),
    path('<int:pk>/edit/', views.guest_edit, name='edit'),
    path('<int:pk>/delete/', views.guest_delete, name='delete'),
    path('api/search/', views.guest_search_api, name='api_search'),
    path('api/scan-id/', views.scan_id_api, name='scan_id'),
]

