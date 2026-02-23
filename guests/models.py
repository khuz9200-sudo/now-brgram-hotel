"""
Guest Model
"""
from django.db import models
from django.utils.translation import gettext_lazy as _


class Guest(models.Model):
    """
    Guest model for managing hotel guests
    """
    GENDER_CHOICES = [
        ('male', _('ذكر / Male')),
        ('female', _('أنثى / Female')),
    ]

    NATIONALITY_CHOICES = [
        ('Saudi Arabia', 'Saudi Arabia'),
        ('United Arab Emirates', 'United Arab Emirates'),
        ('Kuwait', 'Kuwait'),
        ('Bahrain', 'Bahrain'),
        ('Qatar', 'Qatar'),
        ('Oman', 'Oman'),
        ('Yemen', 'Yemen'),
        ('Iraq', 'Iraq'),
        ('Jordan', 'Jordan'),
        ('Syria', 'Syria'),
        ('Lebanon', 'Lebanon'),
        ('Palestine', 'Palestine'),
        ('Egypt', 'Egypt'),
        ('Sudan', 'Sudan'),
        ('Libya', 'Libya'),
        ('Tunisia', 'Tunisia'),
        ('Algeria', 'Algeria'),
        ('Morocco', 'Morocco'),
        ('Mauritania', 'Mauritania'),
        ('Somalia', 'Somalia'),
        ('Djibouti', 'Djibouti'),
        ('Comoros', 'Comoros'),
        ('Turkey', 'Turkey'),
        ('Iran', 'Iran'),
        ('Afghanistan', 'Afghanistan'),
        ('Pakistan', 'Pakistan'),
        ('India', 'India'),
        ('Bangladesh', 'Bangladesh'),
        ('Sri Lanka', 'Sri Lanka'),
        ('Nepal', 'Nepal'),
        ('Maldives', 'Maldives'),
        ('China', 'China'),
        ('Japan', 'Japan'),
        ('South Korea', 'South Korea'),
        ('North Korea', 'North Korea'),
        ('Thailand', 'Thailand'),
        ('Vietnam', 'Vietnam'),
        ('Malaysia', 'Malaysia'),
        ('Singapore', 'Singapore'),
        ('Indonesia', 'Indonesia'),
        ('Philippines', 'Philippines'),
        ('Myanmar', 'Myanmar'),
        ('Cambodia', 'Cambodia'),
        ('Laos', 'Laos'),
        ('Brunei', 'Brunei'),
        ('East Timor', 'East Timor'),
        ('Mongolia', 'Mongolia'),
        ('United Kingdom', 'United Kingdom'),
        ('France', 'France'),
        ('Germany', 'Germany'),
        ('Italy', 'Italy'),
        ('Spain', 'Spain'),
        ('Portugal', 'Portugal'),
        ('Netherlands', 'Netherlands'),
        ('Belgium', 'Belgium'),
        ('Switzerland', 'Switzerland'),
        ('Austria', 'Austria'),
        ('Sweden', 'Sweden'),
        ('Norway', 'Norway'),
        ('Denmark', 'Denmark'),
        ('Finland', 'Finland'),
        ('Iceland', 'Iceland'),
        ('Ireland', 'Ireland'),
        ('Poland', 'Poland'),
        ('Czech Republic', 'Czech Republic'),
        ('Slovakia', 'Slovakia'),
        ('Hungary', 'Hungary'),
        ('Romania', 'Romania'),
        ('Bulgaria', 'Bulgaria'),
        ('Greece', 'Greece'),
        ('Croatia', 'Croatia'),
        ('Slovenia', 'Slovenia'),
        ('Serbia', 'Serbia'),
        ('Bosnia and Herzegovina', 'Bosnia and Herzegovina'),
        ('Montenegro', 'Montenegro'),
        ('North Macedonia', 'North Macedonia'),
        ('Albania', 'Albania'),
        ('Kosovo', 'Kosovo'),
        ('Russia', 'Russia'),
        ('Ukraine', 'Ukraine'),
        ('Belarus', 'Belarus'),
        ('Moldova', 'Moldova'),
        ('Lithuania', 'Lithuania'),
        ('Latvia', 'Latvia'),
        ('Estonia', 'Estonia'),
        ('Georgia', 'Georgia'),
        ('Armenia', 'Armenia'),
        ('Azerbaijan', 'Azerbaijan'),
        ('Kazakhstan', 'Kazakhstan'),
        ('Uzbekistan', 'Uzbekistan'),
        ('Turkmenistan', 'Turkmenistan'),
        ('Kyrgyzstan', 'Kyrgyzstan'),
        ('Tajikistan', 'Tajikistan'),
        ('United States', 'United States'),
        ('Canada', 'Canada'),
        ('Mexico', 'Mexico'),
        ('Brazil', 'Brazil'),
        ('Argentina', 'Argentina'),
        ('Chile', 'Chile'),
        ('Colombia', 'Colombia'),
        ('Peru', 'Peru'),
        ('Venezuela', 'Venezuela'),
        ('Ecuador', 'Ecuador'),
        ('Bolivia', 'Bolivia'),
        ('Paraguay', 'Paraguay'),
        ('Uruguay', 'Uruguay'),
        ('Guyana', 'Guyana'),
        ('Suriname', 'Suriname'),
        ('Australia', 'Australia'),
        ('New Zealand', 'New Zealand'),
        ('Papua New Guinea', 'Papua New Guinea'),
        ('Fiji', 'Fiji'),
        ('South Africa', 'South Africa'),
        ('Nigeria', 'Nigeria'),
        ('Ethiopia', 'Ethiopia'),
        ('Kenya', 'Kenya'),
        ('Tanzania', 'Tanzania'),
        ('Uganda', 'Uganda'),
        ('Ghana', 'Ghana'),
        ('Ivory Coast', 'Ivory Coast'),
        ('Cameroon', 'Cameroon'),
        ('Senegal', 'Senegal'),
        ('Mali', 'Mali'),
        ('Niger', 'Niger'),
        ('Burkina Faso', 'Burkina Faso'),
        ('Zimbabwe', 'Zimbabwe'),
        ('Malawi', 'Malawi'),
        ('Zambia', 'Zambia'),
        ('Mozambique', 'Mozambique'),
        ('Angola', 'Angola'),
        ('Namibia', 'Namibia'),
        ('Botswana', 'Botswana'),
        ('Rwanda', 'Rwanda'),
        ('Burundi', 'Burundi'),
        ('Gabon', 'Gabon'),
        ('Congo', 'Congo'),
        ('DR Congo', 'DR Congo'),
        ('Chad', 'Chad'),
        ('Central African Republic', 'Central African Republic'),
        ('Eritrea', 'Eritrea'),
    ]
    
    # Personal Information
    name_ar = models.CharField(
        max_length=200,
        verbose_name=_('الاسم | Name')
    )

    name_en = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name=_('الاسم | Name')
    )

    tribe = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_('القبيلة | Last Name')
    )
    
    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES,
        blank=True,
        null=True,
        verbose_name=_('الجنس / Gender')
    )
    
    # Contact Information
    phone = models.CharField(
        max_length=20,
        verbose_name=_('رقم الهاتف / Phone'),
        db_index=True
    )
    
    email = models.EmailField(
        blank=True,
        null=True,
        verbose_name=_('البريد الإلكتروني / Email')
    )
    
    # Identification
    id_type = models.CharField(
        max_length=50,
        default='national_id',
        verbose_name=_('نوع الهوية | ID Type'),
        choices=[
            ('national_id', 'بطاقة الهوية | National ID'),
            ('passport', 'جواز سفر | Passport'),
            ('residence', 'بطاقة الإقامة | Residence Card'),
        ]
    )
    
    id_number = models.CharField(
        max_length=50,
        verbose_name=_('رقم الهوية / ID Number'),
        db_index=True
    )

    date_of_birth = models.DateField(
        blank=True,
        null=True,
        verbose_name=_('تاريخ الميلاد / Date of Birth')
    )

    id_issue_date = models.DateField(
        blank=True,
        null=True,
        verbose_name=_('تاريخ الإصدار / Issue Date')
    )

    id_expiry_date = models.DateField(
        blank=True,
        null=True,
        verbose_name=_('تاريخ الانتهاء / Expiry Date')
    )
    
    nationality = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        choices=NATIONALITY_CHOICES,
        verbose_name=_('الجنسية / Nationality')
    )
    
    # Additional Information
    address = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('العنوان / Address')
    )

    # Company Information
    company_name = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name=_('اسم الشركة / Company Name')
    )
    
    company_cr_number = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name=_('السجل التجاري / CR Number')
    )
    
    company_tax_number = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name=_('الرقم الضريبي / Tax Number')
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('ملاحظات / Notes')
    )
    
    # Metadata
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('تاريخ الإنشاء / Created At')
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('تاريخ التحديث / Updated At')
    )
    
    class Meta:
        verbose_name = _('نزيل / Guest')
        verbose_name_plural = _('النزلاء / Guests')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['phone']),
            models.Index(fields=['id_number']),
            models.Index(fields=['name_ar']),
            models.Index(fields=['nationality']),
            models.Index(fields=['id_type']),
        ]
    
    def __str__(self):
        return f"{self.name_ar} - {self.phone}"
    
    def get_name(self, language='ar'):
        """Get guest name in specified language"""
        if language == 'en' and self.name_en:
            return self.name_en
        return self.name_ar
    
    @property
    def total_reservations(self):
        """Get total number of reservations"""
        return self.reservations.count()

    @property
    def active_reservations(self):
        """Get active reservations (check-in date <= today <= check-out)"""
        from django.utils import timezone
        from datetime import datetime
        today = timezone.now().date()
        today_end = datetime.combine(today, datetime.max.time())

        return self.reservations.filter(
            check_in__lte=today_end,
            check_out__gte=today
        ).count()

