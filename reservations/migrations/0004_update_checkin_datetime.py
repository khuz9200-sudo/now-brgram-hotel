# Generated migration to update check_in dates to datetime

from django.db import migrations
from django.utils import timezone


def update_checkin_to_datetime(apps, schema_editor):
    """
    Update existing check_in dates to datetime by adding default time (12:00 PM)
    """
    Reservation = apps.get_model('reservations', 'Reservation')
    
    for reservation in Reservation.objects.all():
        if reservation.check_in:
            # If check_in is already a datetime, skip
            if hasattr(reservation.check_in, 'hour'):
                continue
            
            # Convert date to datetime with 12:00 PM as default time
            from datetime import datetime, time
            check_in_datetime = datetime.combine(
                reservation.check_in,
                time(12, 0)  # 12:00 PM
            )
            
            # Make it timezone aware
            check_in_datetime = timezone.make_aware(check_in_datetime)
            
            reservation.check_in = check_in_datetime
            reservation.save(update_fields=['check_in'])


def reverse_update(apps, schema_editor):
    """
    Reverse migration - convert datetime back to date
    """
    Reservation = apps.get_model('reservations', 'Reservation')
    
    for reservation in Reservation.objects.all():
        if reservation.check_in and hasattr(reservation.check_in, 'date'):
            reservation.check_in = reservation.check_in.date()
            reservation.save(update_fields=['check_in'])


class Migration(migrations.Migration):

    dependencies = [
        ('reservations', '0003_alter_reservation_check_in'),
    ]

    operations = [
        migrations.RunPython(update_checkin_to_datetime, reverse_update),
    ]

