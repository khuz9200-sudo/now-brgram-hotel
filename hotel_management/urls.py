"""
URL configuration for hotel_management project.
"""
from django.contrib import admin
from django.urls import path, include
from django.http import HttpResponse
from django.conf import settings
from django.conf.urls.static import static
from django.conf.urls.i18n import i18n_patterns
from reservations.views import scan_import_guest

def health_check(request):

    return HttpResponse("OK")


def plain_page(request):
    return HttpResponse(
        "<html><head><meta charset='utf-8'></head>"
        "<body style='font-family: Arial, sans-serif; background:#fff; color:#111;'>"
        "<h1>Plain OK</h1><p>Rendering HTML without templates or CSS.</p>"
        "</body></html>",
        content_type="text/html",
    )


urlpatterns = [
    path('health/', health_check),
    path('plain/', plain_page),
    # API endpoint for scanner agent (Excluded from i18n to prevent redirects)
    path('reservations/scan/import/', scan_import_guest),
    path('admin/', admin.site.urls),
    path('i18n/', include('django.conf.urls.i18n')),
]

# Add i18n patterns for multilingual support
urlpatterns += i18n_patterns(
    path('', include('core.urls')),
    path('accounts/', include('accounts.urls')),
    path('guests/', include('guests.urls')),
    path('reservations/', include('reservations.urls')),
    path('invoices/', include('invoices.urls')),
    path('expenses/', include('expenses.urls')),
    path('reports/', include('reports.urls')),
    path('payroll/', include('payroll.urls')),
)

from django.views.static import serve
from django.urls import re_path

# Serve media files in both development and production (since using Waitress directly)
urlpatterns += [
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.STATIC_ROOT}),
]

