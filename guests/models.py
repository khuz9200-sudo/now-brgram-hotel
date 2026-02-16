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
        ('Saudi Arabia', 'السعودية / Saudi Arabia'),
        ('United Arab Emirates', 'الإمارات / United Arab Emirates'),
        ('Kuwait', 'الكويت / Kuwait'),
        ('Bahrain', 'البحرين / Bahrain'),
        ('Qatar', 'قطر / Qatar'),
        ('Oman', 'عمان / Oman'),
        ('Yemen', 'اليمن / Yemen'),
        ('Iraq', 'العراق / Iraq'),
        ('Jordan', 'الأردن / Jordan'),
        ('Syria', 'سوريا / Syria'),
        ('Lebanon', 'لبنان / Lebanon'),
        ('Palestine', 'فلسطين / Palestine'),
        ('Egypt', 'مصر / Egypt'),
        ('Sudan', 'السودان / Sudan'),
        ('Libya', 'ليبيا / Libya'),
        ('Tunisia', 'تونس / Tunisia'),
        ('Algeria', 'الجزائر / Algeria'),
        ('Morocco', 'المغرب / Morocco'),
        ('Mauritania', 'موريتانيا / Mauritania'),
        ('Somalia', 'الصومال / Somalia'),
        ('Djibouti', 'جيبوتي / Djibouti'),
        ('Comoros', 'جزر القمر / Comoros'),
        ('Turkey', 'تركيا / Turkey'),
        ('Iran', 'إيران / Iran'),
        ('Afghanistan', 'أفغانستان / Afghanistan'),
        ('Pakistan', 'باكستان / Pakistan'),
        ('India', 'الهند / India'),
        ('Bangladesh', 'بنغلاديش / Bangladesh'),
        ('Sri Lanka', 'سريلانكا / Sri Lanka'),
        ('Nepal', 'نيبال / Nepal'),
        ('Maldives', 'المالديف / Maldives'),
        ('China', 'الصين / China'),
        ('Japan', 'اليابان / Japan'),
        ('South Korea', 'كوريا الجنوبية / South Korea'),
        ('North Korea', 'كوريا الشمالية / North Korea'),
        ('Thailand', 'تايلاند / Thailand'),
        ('Vietnam', 'فيتنام / Vietnam'),
        ('Malaysia', 'ماليزيا / Malaysia'),
        ('Singapore', 'سنغافورة / Singapore'),
        ('Indonesia', 'إندونيسيا / Indonesia'),
        ('Philippines', 'الفلبين / Philippines'),
        ('Myanmar', 'ميانمار / Myanmar'),
        ('Cambodia', 'كمبوديا / Cambodia'),
        ('Laos', 'لاوس / Laos'),
        ('Brunei', 'بروناي / Brunei'),
        ('East Timor', 'تيمور الشرقية / East Timor'),
        ('Mongolia', 'منغوليا / Mongolia'),
        ('United Kingdom', 'المملكة المتحدة / United Kingdom'),
        ('France', 'فرنسا / France'),
        ('Germany', 'ألمانيا / Germany'),
        ('Italy', 'إيطاليا / Italy'),
        ('Spain', 'إسبانيا / Spain'),
        ('Portugal', 'البرتغال / Portugal'),
        ('Netherlands', 'هولندا / Netherlands'),
        ('Belgium', 'بلجيكا / Belgium'),
        ('Switzerland', 'سويسرا / Switzerland'),
        ('Austria', 'النمسا / Austria'),
        ('Sweden', 'السويد / Sweden'),
        ('Norway', 'النرويج / Norway'),
        ('Denmark', 'الدنمارك / Denmark'),
        ('Finland', 'فنلندا / Finland'),
        ('Iceland', 'آيسلندا / Iceland'),
        ('Ireland', 'أيرلندا / Ireland'),
        ('Poland', 'بولندا / Poland'),
        ('Czech Republic', 'التشيك / Czech Republic'),
        ('Slovakia', 'سلوفاكيا / Slovakia'),
        ('Hungary', 'المجر / Hungary'),
        ('Romania', 'رومانيا / Romania'),
        ('Bulgaria', 'بلغاريا / Bulgaria'),
        ('Greece', 'اليونان / Greece'),
        ('Croatia', 'كرواتيا / Croatia'),
        ('Slovenia', 'سلوفينيا / Slovenia'),
        ('Serbia', 'صربيا / Serbia'),
        ('Bosnia and Herzegovina', 'البوسنة والهرسك / Bosnia and Herzegovina'),
        ('Montenegro', 'الجبل الأسود / Montenegro'),
        ('North Macedonia', 'مقدونيا / North Macedonia'),
        ('Albania', 'ألبانيا / Albania'),
        ('Kosovo', 'كوسوفو / Kosovo'),
        ('Russia', 'روسيا / Russia'),
        ('Ukraine', 'أوكرانيا / Ukraine'),
        ('Belarus', 'بيلاروسيا / Belarus'),
        ('Moldova', 'مولدوفا / Moldova'),
        ('Lithuania', 'ليتوانيا / Lithuania'),
        ('Latvia', 'لاتفيا / Latvia'),
        ('Estonia', 'إستونيا / Estonia'),
        ('Georgia', 'جورجيا / Georgia'),
        ('Armenia', 'أرمينيا / Armenia'),
        ('Azerbaijan', 'أذربيجان / Azerbaijan'),
        ('Kazakhstan', 'كازاخستان / Kazakhstan'),
        ('Uzbekistan', 'أوزبكستان / Uzbekistan'),
        ('Turkmenistan', 'تركمانستان / Turkmenistan'),
        ('Kyrgyzstan', 'قيرغيزستان / Kyrgyzstan'),
        ('Tajikistan', 'طاجيكستان / Tajikistan'),
        ('United States', 'الولايات المتحدة / United States'),
        ('Canada', 'كندا / Canada'),
        ('Mexico', 'المكسيك / Mexico'),
        ('Brazil', 'البرازيل / Brazil'),
        ('Argentina', 'الأرجنتين / Argentina'),
        ('Chile', 'تشيلي / Chile'),
        ('Colombia', 'كولومبيا / Colombia'),
        ('Peru', 'بيرو / Peru'),
        ('Venezuela', 'فنزويلا / Venezuela'),
        ('Ecuador', 'الإكوادور / Ecuador'),
        ('Bolivia', 'بوليفيا / Bolivia'),
        ('Paraguay', 'باراغواي / Paraguay'),
        ('Uruguay', 'أوروغواي / Uruguay'),
        ('Guyana', 'غيانا / Guyana'),
        ('Suriname', 'سورينام / Suriname'),
        ('Australia', 'أستراليا / Australia'),
        ('New Zealand', 'نيوزيلندا / New Zealand'),
        ('Papua New Guinea', 'بابوا غينيا الجديدة / Papua New Guinea'),
        ('Fiji', 'فيجي / Fiji'),
        ('South Africa', 'جنوب أفريقيا / South Africa'),
        ('Nigeria', 'نيجيريا / Nigeria'),
        ('Ethiopia', 'إثيوبيا / Ethiopia'),
        ('Kenya', 'كينيا / Kenya'),
        ('Tanzania', 'تنزانيا / Tanzania'),
        ('Uganda', 'أوغندا / Uganda'),
        ('Ghana', 'غانا / Ghana'),
        ('Ivory Coast', 'ساحل العاج / Ivory Coast'),
        ('Cameroon', 'الكاميرون / Cameroon'),
        ('Senegal', 'السنغال / Senegal'),
        ('Mali', 'مالي / Mali'),
        ('Niger', 'النيجر / Niger'),
        ('Burkina Faso', 'بوركينا فاسو / Burkina Faso'),
        ('Zimbabwe', 'زيمبابوي / Zimbabwe'),
        ('Malawi', 'ملاوي / Malawi'),
        ('Zambia', 'زامبيا / Zambia'),
        ('Mozambique', 'موزمبيق / Mozambique'),
        ('Angola', 'أنغولا / Angola'),
        ('Namibia', 'ناميبيا / Namibia'),
        ('Botswana', 'بوتسوانا / Botswana'),
        ('Rwanda', 'رواندا / Rwanda'),
        ('Burundi', 'بوروندي / Burundi'),
        ('Gabon', 'الغابون / Gabon'),
        ('Congo', 'الكونغو / Congo'),
        ('DR Congo', 'الكونغو الديمقراطية / DR Congo'),
        ('Chad', 'تشاد / Chad'),
        ('Central African Republic', 'أفريقيا الوسطى / Central African Republic'),
        ('Eritrea', 'إريتريا / Eritrea'),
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

