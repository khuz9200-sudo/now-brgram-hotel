"""
Admin configuration for reservations app
"""
from django.contrib import admin
from .models import Reservation


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ['guest', 'room', 'check_in', 'check_out', 'payment_method', 'total_amount']
    list_filter = ['payment_method', 'check_in', 'check_out']
    search_fields = ['guest__name_ar', 'guest__phone', 'room__room_number']
    date_hierarchy = 'check_in'
    readonly_fields = ['created_at', 'updated_at']

