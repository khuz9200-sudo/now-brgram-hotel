"""
Celery configuration for hotel_management project.
"""
import os
from celery import Celery
from decouple import config

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hotel_management.settings')

app = Celery('hotel_management')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Configure Celery to use Redis
app.conf.broker_url = config('REDIS_URL', default='redis://localhost:6379/0')
app.conf.result_backend = config('REDIS_URL', default='redis://localhost:6379/0')

