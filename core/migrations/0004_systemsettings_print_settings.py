# Generated migration for print_settings field

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0003_alter_room_options_alter_room_unique_together_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='systemsettings',
            name='print_settings',
            field=models.JSONField(blank=True, default=dict, help_text='إعدادات الطباعة والهوامش والرؤوس والتذييلات / Print margins, headers, footers', verbose_name='إعدادات الطباعة / Print Settings'),
        ),
    ]

