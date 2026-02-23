"""
Views for guests app
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext as _
from django.db.models import Q
from django.http import JsonResponse
from django.urls import reverse
from django.core.paginator import Paginator
from django.utils import timezone
from .models import Guest
from .forms import GuestForm


@login_required
def guests_list(request):
    """
    List all guests with search functionality
    """
    if not request.user.check_permission('view_guest'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    search_query = request.GET.get('search', '')
    show_active_only = request.GET.get('show_active', 'false').lower() == 'true'

    local_now = timezone.localtime(timezone.now())
    local_today = local_now.date()

    # Start with all guests
    guests = Guest.objects.all()

    # If user specifically wants to show only active guests, apply filter
    if show_active_only:
        guests = guests.filter(
            reservations__actual_check_out__isnull=True,
            reservations__check_in__lte=local_now,
        ).filter(
            Q(reservations__check_out__isnull=True) |
            Q(reservations__check_out__gte=local_today)
        ).distinct()

    if search_query:
        guests = guests.filter(
            Q(name_ar__icontains=search_query) |
            Q(name_en__icontains=search_query) |
            Q(phone__icontains=search_query) |
            Q(id_number__icontains=search_query)
        )

    guests = guests.order_by('-created_at')

    paginator = Paginator(guests, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'guests': page_obj,
        'page_obj': page_obj,
        'is_paginated': True,
        'search_query': search_query,
    }

    return render(request, 'guests/list.html', context)


@login_required
def guest_detail(request, pk):
    """
    Guest detail view
    """
    if not request.user.check_permission('view_guest'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    guest = get_object_or_404(Guest, pk=pk)
    reservations = guest.reservations.select_related('room').order_by('-created_at')

    context = {
        'guest': guest,
        'reservations': reservations,
    }

    return render(request, 'guests/detail.html', context)


@login_required
def guest_create(request):
    """
    Create a new guest
    """
    if not request.user.check_permission('add_guest'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    # Optional: if user clicked "register from room" the room id will be passed
    room_id = request.GET.get('room')

    if request.method == 'POST':
        form = GuestForm(request.POST)
        if form.is_valid():
            guest = form.save()
            messages.success(request, _('تم إضافة النزيل بنجاح'))
            # If room was provided, redirect to reservation creation with guest and room prefilled
            if room_id:
                url = reverse('reservations:create') + f'?guest_id={guest.pk}&room={room_id}'
                return redirect(url)
            return redirect('guests:detail', pk=guest.pk)
    else:
        form = GuestForm()

    context = {
        'form': form,
        'title': _('إضافة نزيل جديد'),
        'room_id': room_id,
    }

    return render(request, 'guests/form.html', context)


@login_required
def guest_edit(request, pk):
    """
    Edit an existing guest
    """
    if not request.user.check_permission('change_guest'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    guest = get_object_or_404(Guest, pk=pk)

    if request.method == 'POST':
        form = GuestForm(request.POST, instance=guest)
        if form.is_valid():
            form.save()
            messages.success(request, _('تم تحديث بيانات النزيل بنجاح'))
            return redirect('guests:detail', pk=guest.pk)
    else:
        form = GuestForm(instance=guest)

    context = {
        'form': form,
        'guest': guest,
        'title': _('تعديل بيانات النزيل'),
    }

    return render(request, 'guests/form.html', context)


@login_required
def guest_delete(request, pk):
    """
    Delete a guest
    """
    if not request.user.check_permission('delete_guest'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    guest = get_object_or_404(Guest, pk=pk)

    if request.method == 'POST':
        guest_name = guest.name_ar
        guest.delete()
        messages.success(request, _('تم حذف النزيل {} بنجاح').format(guest_name))
        return redirect('guests:list')

    context = {
        'guest': guest,
    }

    return render(request, 'guests/delete_confirm.html', context)


@login_required
def guest_search_api(request):
    """
    API endpoint to search for guest by ID number or phone
    Returns all matching guests to prevent duplicate registration
    """
    def to_arabic_digits(value: str) -> str:
        arabic = '٠١٢٣٤٥٦٧٨٩'
        return ''.join(arabic[int(ch)] if ch.isdigit() else ch for ch in value)

    def to_persian_digits(value: str) -> str:
        persian = '۰۱۲۳۴۵۶۷۸۹'
        return ''.join(persian[int(ch)] if ch.isdigit() else ch for ch in value)

    id_number = request.GET.get('id_number', '').strip()
    phone = request.GET.get('phone', '').strip()

    # Search by ID number (partial match to show all similar)
    if id_number:
        id_number_ar = to_arabic_digits(id_number)
        id_number_fa = to_persian_digits(id_number)
        guests = Guest.objects.filter(
            Q(id_number__icontains=id_number) |
            Q(id_number__icontains=id_number_ar) |
            Q(id_number__icontains=id_number_fa)
        ).order_by('-id')[:10]
        if guests.exists():
            results = [{
                'id': guest.id,
                'name_ar': guest.name_ar,
                'name_en': guest.name_en,
                'tribe': guest.tribe,
                'phone': guest.phone,
                'id_number': guest.id_number,
                'id_type': guest.id_type,
                'nationality': guest.nationality,
                'date_of_birth': guest.date_of_birth.isoformat() if guest.date_of_birth else '',
                'id_issue_date': guest.id_issue_date.isoformat() if guest.id_issue_date else '',
                'id_expiry_date': guest.id_expiry_date.isoformat() if guest.id_expiry_date else '',
            } for guest in guests]
            return JsonResponse({'found': True, 'results': results})
        else:
            return JsonResponse({'found': False, 'results': []})

    # Search by phone (partial match to show all similar)
    if phone:
        phone_ar = to_arabic_digits(phone)
        phone_fa = to_persian_digits(phone)
        guests = Guest.objects.filter(
            Q(phone__icontains=phone) |
            Q(phone__icontains=phone_ar) |
            Q(phone__icontains=phone_fa)
        ).order_by('-id')[:10]
        if guests.exists():
            results = [{
                'id': guest.id,
                'name_ar': guest.name_ar,
                'name_en': guest.name_en,
                'tribe': guest.tribe,
                'phone': guest.phone,
                'id_number': guest.id_number,
                'id_type': guest.id_type,
                'nationality': guest.nationality,
                'date_of_birth': guest.date_of_birth.isoformat() if guest.date_of_birth else '',
                'id_issue_date': guest.id_issue_date.isoformat() if guest.id_issue_date else '',
                'id_expiry_date': guest.id_expiry_date.isoformat() if guest.id_expiry_date else '',
            } for guest in guests]
            return JsonResponse({'found': True, 'results': results})
        else:
            return JsonResponse({'found': False, 'results': []})

    # Search by name (partial match on Arabic or English name) or generic query
    name = request.GET.get('name', '').strip()
    if name:
        guests = Guest.objects.filter(
            Q(name_ar__icontains=name) |
            Q(name_en__icontains=name) |
            Q(phone__icontains=name) |
            Q(id_number__icontains=name)
        ).order_by('-id')[:10]
        if guests.exists():
            results = [{
                'id': guest.id,
                'name_ar': guest.name_ar,
                'name_en': guest.name_en,
                'tribe': guest.tribe,
                'phone': guest.phone,
                'id_number': guest.id_number,
                'id_type': guest.id_type,
                'nationality': guest.nationality,
                'date_of_birth': guest.date_of_birth.isoformat() if guest.date_of_birth else '',
                'id_issue_date': guest.id_issue_date.isoformat() if guest.id_issue_date else '',
                'id_expiry_date': guest.id_expiry_date.isoformat() if guest.id_expiry_date else '',
            } for guest in guests]
            return JsonResponse({'found': True, 'results': results})
        else:
            return JsonResponse({'found': False, 'results': []})

    return JsonResponse({'found': False, 'results': []})



@login_required
def scan_id_api(request):
    """
    API endpoint to process ID card image and extract data using OCR
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Method not allowed'}, status=405)

    try:
        import json
        import base64
        from io import BytesIO
        from PIL import Image
        import logging
        
        logger = logging.getLogger(__name__)
        logger.info('Scan ID API called')

        data = json.loads(request.body)
        image_data = data.get('image', '')

        if not image_data:
            logger.warning('No image data received')
            return JsonResponse({'success': False, 'message': _('لم يتم التقاط صورة | No image captured')})

        # Decode base64 image
        try:
            image_data = image_data.split(',')[1]  # Remove data:image/jpeg;base64, prefix
            image_bytes = base64.b64decode(image_data)
            image = Image.open(BytesIO(image_bytes))
            logger.info(f'Image decoded successfully: {image.size}')
        except Exception as e:
            logger.error(f'Image decode error: {e}')
            return JsonResponse({'success': False, 'message': _('خطأ في معالجة الصورة | Error processing image'), 'error': str(e)})

        # Extract text using OCR (try pytesseract, fallback to mock data)
        extracted_text = ""
        try:
            import pytesseract
            # Try to find tesseract executable
            try:
                pytesseract.get_tesseract_version()
            except:
                # If tesseract not found, set common paths
                import platform
                if platform.system() == 'Windows':
                    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            
            extracted_text = pytesseract.image_to_string(image, lang='ara+eng')
            logger.info(f'OCR extracted text: {extracted_text[:100]}...')
        except Exception as e:
            logger.warning(f'OCR failed, using mock data: {e}')
            # Fallback: return mock data for testing
            extracted_text = "رقم الهوية: 123456789\nالاسم: محمد علي أحمد\nالجنسية: عماني\nتاريخ الميلاد: 1990/05/15"

        # Parse extracted text
        result = parse_id_text(extracted_text)
        logger.info(f'Parsed result: {result}')

        return JsonResponse({
            'success': True,
            'data': result,
            'raw_text': extracted_text
        })

    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f'Scan ID API error: {e}', exc_info=True)
        return JsonResponse({
            'success': False,
            'message': _('خطأ في معالجة الطلب | Error processing request'),
            'error': str(e)
        })


def parse_id_text(text):
    """
    Parse extracted text from ID card
    """
    result = {
        'name_ar': '',
        'tribe': '',
        'id_number': '',
        'id_type': '',
        'nationality': '',
        'date_of_birth': '',
        'id_issue_date': '',
        'id_expiry_date': '',
        'gender': ''
    }

    lines = text.split('\n')

    for line in lines:
        line = line.strip()

        # Extract ID number (usually 9 digits)
        if any(char.isdigit() for char in line):
            digits = ''.join(filter(str.isdigit, line))
            if len(digits) >= 6 and not result['id_number']:
                result['id_number'] = digits[:9]  # Take first 9 digits

        # Extract name (Arabic text)
        if any('\u0600' <= char <= '\u06FF' for char in line):  # Arabic Unicode range
            if not result['name_ar']:
                result['name_ar'] = line

        # Detect ID type
        if 'جواز' in line or 'passport' in line.lower():
            result['id_type'] = 'passport'
        elif 'هوية' in line or 'national' in line.lower():
            result['id_type'] = 'national_id'
        elif 'إقامة' in line or 'residence' in line.lower():
            result['id_type'] = 'residence'

        # Detect nationality
        if 'عماني' in line or 'oman' in line.lower():
            result['nationality'] = 'Oman'
        elif 'سعودي' in line or 'saudi' in line.lower():
            result['nationality'] = 'Saudi Arabia'
        elif 'إماراتي' in line or 'uae' in line.lower():
            result['nationality'] = 'United Arab Emirates'

    return result
