"""
Views for invoices app
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext as _
from django.utils import timezone
from django.core.paginator import Paginator
from django.utils.http import url_has_allowed_host_and_scheme
from django.urls import reverse
from django.db import transaction
from django.http import HttpResponse
from django.template.loader import render_to_string
from decimal import Decimal
import base64
from io import BytesIO
from datetime import datetime, date
from .models import Invoice, InvoiceEditLog, Payment, InvoiceItem
from core.models import SystemSettings
from .forms import InvoiceItemForm


def _recalculate_invoice_totals(invoice):
    """Ensure invoice item totals and invoice totals are calculated correctly."""
    items = list(invoice.items.all())

    for item in items:
        if item.quantity is not None and item.quantity <= 0:
            is_accommodation = (
                (item.description_ar or '').startswith('إقامة') or
                (item.description_en or '').lower().startswith('accommodation')
            )
            if is_accommodation and getattr(invoice, 'reservation', None):
                duration = invoice.reservation.duration_days or 1
                item.quantity = duration if duration > 0 else 1

        item.total = item.quantity * item.unit_price
        item.save(update_fields=['quantity', 'total'])

    invoice.calculate_totals()
    invoice.save(update_fields=['subtotal', 'tax_amount', 'total'])


def _get_safe_next_url(request, default=None):
    """Return a safe next URL from GET/POST or a default.

    Prevents open redirects by allowing only same-host (or relative) URLs.
    """
    raw_next = (request.POST.get('next') or request.GET.get('next') or '').strip()
    if raw_next and url_has_allowed_host_and_scheme(
        raw_next,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return raw_next
    return default


@login_required
def invoices_list(request):
    """
    List all invoices with optimized queries
    Performance fix: Added database indexes and lazy-loading of related objects
    """
    if not request.user.check_permission('view_invoice'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    # PERFORMANCE: Use only necessary select_related + prefetch with Count
    from django.db.models import Prefetch, Count
    
    # Prefetch edit_logs with count annotation to avoid N+1 queries
    invoices = Invoice.objects.select_related(
        'reservation', 'reservation__guest', 'reservation__room'
    ).annotate(
        edit_logs_count=Count('edit_logs')  # Avoid N+1 queries in template
    ).order_by('-invoice_date', '-invoice_number')

    invoice_number = request.GET.get('invoice_number', '').strip()
    id_number = request.GET.get('id_number', '').strip()
    date_str = request.GET.get('date', '').strip()
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()
    hotel = request.GET.get('hotel', '').strip()
    
    # Check if any explicit filter is applied
    has_filters = any([invoice_number, id_number, date_str, start_date, end_date, hotel])
    
    # If not filtering, default to current month
    if not has_filters:
        today = timezone.localdate()
        start_date = today.replace(day=1).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')
        invoices = invoices.filter(invoice_date__gte=start_date, invoice_date__lte=end_date)
    else:
        # Filter by hotel based on room number prefix
        # Hotel 1: rooms 1-5xx, Hotel 2: rooms 6-9xx, 0xx
        if hotel == 'hotel1':
            from django.db.models import Q
            room_filter = Q()
            for prefix in ['1', '2', '3', '4', '5']:
                room_filter |= Q(reservation__room__room_number__istartswith=prefix)
            invoices = invoices.filter(room_filter)
        elif hotel == 'hotel2':
            from django.db.models import Q
            room_filter = Q()
            for prefix in ['6', '7', '8', '9', '0']:
                room_filter |= Q(reservation__room__room_number__istartswith=prefix)
            invoices = invoices.filter(room_filter)
            
        if invoice_number:
            invoices = invoices.filter(invoice_number__icontains=invoice_number)
            
        if id_number:
            invoices = invoices.filter(reservation__guest__id_number__icontains=id_number)

        if date_str:
            try:
                invoices = invoices.filter(invoice_date=date_str)
            except (TypeError, ValueError):
                pass
                
        if start_date:
            try:
                invoices = invoices.filter(invoice_date__gte=start_date)
            except (TypeError, ValueError):
                pass
                
        if end_date:
            try:
                invoices = invoices.filter(invoice_date__lte=end_date)
            except (TypeError, ValueError):
                pass

    paginator = Paginator(invoices, 50)  # Show 50 invoices per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'invoices': page_obj,
        'filter_invoice_number': invoice_number,
        'filter_id_number': id_number,
        'filter_date': date_str,
        'filter_start_date': start_date,
        'filter_end_date': end_date,
        'filter_hotel': hotel,
        'is_paginated': True,
        'page_obj': page_obj,
    }

    return render(request, 'invoices/list.html', context)


@login_required
def invoice_detail(request, pk):
    """
    Invoice detail view - with optimized queries
    """
    if not request.user.check_permission('view_invoice'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    invoice = get_object_or_404(
        Invoice.objects.select_related('reservation', 'reservation__guest'),
        pk=pk
    )

    _recalculate_invoice_totals(invoice)

    # Load edit logs separately (only 20 most recent)
    edit_logs = invoice.edit_logs.all()[:20]

    context = {
        'invoice': invoice,
        'edit_logs': edit_logs,
    }

    return render(request, 'invoices/detail.html', context)


from .models import Invoice, InvoiceEditLog, Payment

@login_required
def invoice_settle(request, pk):
    """Settle an unpaid invoice (superuser only) - Supports partial payments - Optimized."""

    if not request.user.check_permission('change_invoice'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    # PERFORMANCE: Only load necessary related objects
    invoice = get_object_or_404(
        Invoice.objects.select_related('reservation', 'reservation__guest', 'reservation__room'),
        pk=pk,
    )

    next_url = _get_safe_next_url(
        request,
        default=reverse('invoices:detail', kwargs={'pk': invoice.pk}),
    )
    today = timezone.localdate()

    payment_choices = [
        (value, label)
        for (value, label) in Invoice.PAYMENT_METHOD_CHOICES
        if value != Invoice.PAYMENT_METHOD_UNPAID
    ]
    allowed_methods = {value for (value, _label) in payment_choices}

    if request.method == 'POST':
        new_method = (request.POST.get('payment_method') or '').strip()
        amount_to_pay_str = (request.POST.get('amount_to_pay') or '0').strip()
        
        try:
            amount_to_pay = Decimal(amount_to_pay_str)
        except:
            amount_to_pay = Decimal('0')

        if not new_method or new_method not in allowed_methods:
            messages.error(request, _('يرجى اختيار طريقة دفع صحيحة'))
        elif amount_to_pay <= 0:
             messages.error(request, _('يرجى إدخال مبلغ صحيح'))
        else:
            with transaction.atomic():
                # 1. Create Payment Record (NEW)
                Payment.objects.create(
                    invoice=invoice,
                    amount=amount_to_pay,
                    payment_method=new_method,
                    payment_date=today,
                    created_by=request.user,
                    note=_("تسديد آلي عبر النظام")
                )

                # 2. Update Invoice Totals
                # Payment.save() already calls invoice.update_payment_status() which updates amount_paid
                # We need to reload the invoice to get the updated amount_paid from the DB
                invoice.refresh_from_db()
                
                if invoice.is_fully_paid:
                     invoice.payment_method = new_method 
                     invoice.save(update_fields=['payment_method'])
                
                invoice.modified_by = request.user
                invoice.modified_at = timezone.now()
                invoice.save(update_fields=['modified_by', 'modified_at'])

                # 3. Log (Optional, but good for redundancy)
                settle_token = '[PAYMENT]'
                status_msg = _('مدفوع بالكامل') if invoice.is_fully_paid else _('دفع جزئي')
                
                InvoiceEditLog.objects.create(
                    invoice=invoice,
                    edited_by=request.user,
                    note=(
                        f"{settle_token} {status_msg} "
                        + (
                            _('تم دفع مبلغ %(amount)s عبر %(method)s. المتبقي: %(remain)s')
                             % {
                                 'amount': amount_to_pay,
                                 'method': dict(Invoice.PAYMENT_METHOD_CHOICES).get(new_method, new_method),
                                 'remain': invoice.remaining_balance
                             }
                        )
                    ),
                )

            messages.success(request, _('تم تسجيل الدفعة بنجاح'))
            return redirect(next_url)

    # Pre-fill amount with remaining balance
    remaining = invoice.total - invoice.amount_paid
    
    context = {
        'invoice': invoice,
        'payment_choices': payment_choices,
        'today': today,
        'next_url': next_url,
        'remaining': remaining,
    }
    return render(request, 'invoices/settle.html', context)


@login_required
def invoice_professional(request, pk):
    """
    Professional invoice view with all details - optimized
    """
    if not request.user.check_permission('view_invoice'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    # PERFORMANCE: Only load necessary related objects
    invoice = get_object_or_404(
        Invoice.objects.select_related(
            'reservation',
            'reservation__guest',
            'reservation__room',
        ).prefetch_related('items'),
        pk=pk
    )

    _recalculate_invoice_totals(invoice)

    system_settings = SystemSettings.load()

    # Calculate tax percentage for display
    invoice.tax_percentage = system_settings.tax_percentage

    context = {
        'invoice': invoice,
        'system_settings': system_settings,
    }

    return render(request, 'invoices/invoice_professional.html', context)


@login_required
def invoice_add_item(request, pk):
    """Add an item to the invoice."""
    if not request.user.check_permission('change_invoice'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    invoice = get_object_or_404(Invoice, pk=pk)
    
    if request.method == 'POST':
        form = InvoiceItemForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            item.invoice = invoice
            item.save()  # This calls invoice.calculate_totals() inside save()
            
            InvoiceEditLog.objects.create(
                invoice=invoice,
                edited_by=request.user,
                note=f"إضافة بند: {item.description_ar} ({item.total})"
            )
            
            messages.success(request, _('تم إضافة البند بنجاح'))
            return redirect('invoices:detail', pk=pk)
    else:
        form = InvoiceItemForm()
        
    return render(request, 'invoices/add_item.html', {'form': form, 'invoice': invoice})


@login_required
def invoice_pdf(request, pk):
    """
    Generate printable PDF invoice (HTML version for better Arabic support)
    """
    if not request.user.check_permission('view_invoice'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    invoice = get_object_or_404(
        Invoice.objects.select_related(
            'reservation',
            'reservation__guest',
            'reservation__room',
                    ).prefetch_related('items'),
        pk=pk
    )

    _recalculate_invoice_totals(invoice)

    system_settings = SystemSettings.load()

    context = {
        'invoice': invoice,
        'system_settings': system_settings,
    }

    return render(request, 'invoices/invoice_pdf.html', context)


@login_required
def invoice_pdf_old(request, pk):
    """
    Generate PDF invoice using ReportLab (OLD VERSION - has Arabic display issues)
    """
    if not request.user.check_permission('view_invoice'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
        from io import BytesIO

        invoice = get_object_or_404(
            Invoice.objects.select_related(
                'reservation',
                'reservation__guest',
                'reservation__room',
                            ).prefetch_related('items'),
            pk=pk
        )

        system_settings = SystemSettings.load()

        # Create PDF buffer
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)

        # Container for PDF elements
        elements = []

        # Styles
        styles = getSampleStyleSheet()

        # Create custom styles for RTL (Arabic)
        if invoice.language == 'ar':
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#0d6efd'),
                alignment=TA_RIGHT,
                spaceAfter=12,
            )

            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=14,
                textColor=colors.HexColor('#0d6efd'),
                alignment=TA_RIGHT,
                spaceAfter=6,
            )

            normal_style = ParagraphStyle(
                'CustomNormal',
                parent=styles['Normal'],
                fontSize=10,
                alignment=TA_RIGHT,
            )
        else:
            title_style = styles['Heading1']
            heading_style = styles['Heading2']
            normal_style = styles['Normal']

        # Title
        if invoice.language == 'ar':
            elements.append(Paragraph(system_settings.company_name_ar, title_style))
            elements.append(Paragraph('فاتورة رسمية', heading_style))
        else:
            elements.append(Paragraph(system_settings.company_name_en, title_style))
            elements.append(Paragraph('OFFICIAL INVOICE', heading_style))

        elements.append(Spacer(1, 0.5*cm))

        # Invoice Info Table
        invoice_info_data = [
            [_('رقم الفاتورة:'), invoice.invoice_number],
            [_('تاريخ الإصدار:'), invoice.invoice_date.strftime('%d/%m/%Y')],
            [_('الحالة:'), invoice.get_status_display()],
        ]

        invoice_info_table = Table(invoice_info_data, colWidths=[5*cm, 10*cm])
        invoice_info_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT' if invoice.language == 'ar' else 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))

        elements.append(invoice_info_table)
        elements.append(Spacer(1, 0.5*cm))

        # Guest Info
        if invoice.language == 'ar':
            elements.append(Paragraph('بيانات النزيل', heading_style))
        else:
            elements.append(Paragraph('Guest Information', heading_style))

        guest_data = [
            [_('الاسم:'), invoice.reservation.guest.name_ar if invoice.language == 'ar' else invoice.reservation.guest.name_en or invoice.reservation.guest.name_ar],
            [_('رقم الهوية:'), invoice.reservation.guest.id_number],
            [_('رقم الهاتف:'), invoice.reservation.guest.phone],
            [_('الجنسية:'), invoice.reservation.guest.nationality],
        ]

        guest_table = Table(guest_data, colWidths=[5*cm, 10*cm])
        guest_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT' if invoice.language == 'ar' else 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))

        elements.append(guest_table)
        elements.append(Spacer(1, 0.5*cm))

        # Reservation Info
        if invoice.language == 'ar':
            elements.append(Paragraph('بيانات الإقامة', heading_style))
        else:
            elements.append(Paragraph('Reservation Information', heading_style))

        check_out_dt = invoice.reservation.actual_check_out
        if check_out_dt:
            check_out_label = check_out_dt.strftime('%d/%m/%Y %H:%M')
        elif invoice.reservation.check_out:
            check_out_label = invoice.reservation.check_out.strftime('%d/%m/%Y')
        else:
            check_out_label = '-'
        reservation_data = [
            [_('رقم الغرفة:'), invoice.reservation.room.room_number],
            [_('نوع الغرفة:'), invoice.reservation.room.get_room_type_display()],
            [_('تاريخ الدخول:'), invoice.reservation.check_in.strftime('%d/%m/%Y %H:%M')],
            [_('تاريخ الخروج:'), check_out_label],
            [_('عدد الليالي:'), str(invoice.reservation.duration_days)],
        ]

        reservation_table = Table(reservation_data, colWidths=[5*cm, 10*cm])
        reservation_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT' if invoice.language == 'ar' else 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))

        elements.append(reservation_table)
        elements.append(Spacer(1, 0.5*cm))

        # Invoice Items
        if invoice.language == 'ar':
            elements.append(Paragraph('تفاصيل الرسوم', heading_style))
            items_header = ['الإجمالي', 'سعر الوحدة', 'الكمية', 'الوصف', '#']
        else:
            elements.append(Paragraph('Invoice Items', heading_style))
            items_header = ['#', 'Description', 'Quantity', 'Unit Price', 'Total']

        items_data = [items_header]

        for idx, item in enumerate(invoice.items.all(), 1):
            desc = item.description_ar if invoice.language == 'ar' else (item.description_en or item.description_ar)
            if invoice.language == 'ar':
                items_data.append([
                    f"{item.total:.2f}",
                    f"{item.unit_price:.2f}",
                    str(item.quantity),
                    desc,
                    str(idx)
                ])
            else:
                items_data.append([
                    str(idx),
                    desc,
                    str(item.quantity),
                    f"{item.unit_price:.2f}",
                    f"{item.total:.2f}"
                ])

        items_table = Table(items_data, colWidths=[1.5*cm, 8*cm, 2*cm, 3*cm, 3*cm])
        items_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e7f1ff')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#0d6efd')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ]))

        elements.append(items_table)
        elements.append(Spacer(1, 0.5*cm))

        # Totals
        totals_data = [
            [_('المجموع الفرعي:'), f"{invoice.subtotal:.2f} {_('ريال')}"],
        ]

        if invoice.discount > 0:
            totals_data.append([_('الخصم:'), f"- {invoice.discount:.2f} {_('ريال')}"])

        totals_data.append([f"{_('الضريبة')} ({system_settings.tax_percentage}%):", f"{invoice.tax_amount:.2f} {_('ريال')}"])
        totals_data.append([_('الإجمالي النهائي:'), f"{invoice.total:.2f} {_('ريال')}"])

        totals_table = Table(totals_data, colWidths=[10*cm, 5*cm])
        totals_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -2), 10),
            ('FONTSIZE', (0, -1), (-1, -1), 12),
            ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor('#0d6efd')),
            ('LINEABOVE', (0, -1), (-1, -1), 2, colors.HexColor('#0d6efd')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))

        elements.append(totals_table)
        elements.append(Spacer(1, 1*cm))

        # Footer
        if invoice.language == 'ar':
            elements.append(Paragraph('شكراً لتعاملكم معنا', title_style))
        else:
            elements.append(Paragraph('Thank You For Your Business', title_style))

        # Build PDF
        doc.build(elements)

        # Get PDF value
        pdf = buffer.getvalue()
        buffer.close()

        # Create response
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="invoice_{invoice.invoice_number}.pdf"'
        response.write(pdf)

        return response

    except ImportError:
        messages.warning(request, _('مكتبة ReportLab غير مثبتة. يرجى تثبيتها لتوليد ملفات PDF'))
        return redirect('invoices:professional', pk=pk)


@login_required
def invoice_auto_print(request, pk):
    """
    Auto-print page - opens invoice in print-ready format and triggers print automatically
    """
    if not request.user.check_permission('view_invoice'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    invoice = get_object_or_404(
        Invoice.objects.select_related('reservation', 'reservation__guest', 'reservation__room'),
        pk=pk
    )

    _recalculate_invoice_totals(invoice)

    reservation = invoice.reservation
    if reservation and not reservation.id_image_combined and (reservation.id_image_front or reservation.id_image_back):
        def _open_data_url(data_url):
            if not data_url:
                return None
            if ',' in data_url:
                _, b64 = data_url.split(',', 1)
            else:
                b64 = data_url
            try:
                raw = base64.b64decode(b64)
            except Exception:
                return None
            from PIL import Image
            return Image.open(BytesIO(raw))

        try:
            from PIL import Image
            front_img = _open_data_url(reservation.id_image_front)
            back_img = _open_data_url(reservation.id_image_back)
            if front_img and back_img:
                front_img = front_img.convert('RGB')
                back_img = back_img.convert('RGB')
                target_h = max(front_img.height, back_img.height)
                def _resize_to_height(img, height):
                    if img.height == height:
                        return img
                    ratio = height / float(img.height)
                    new_w = max(1, int(img.width * ratio))
                    return img.resize((new_w, height), Image.LANCZOS)
                front_resized = _resize_to_height(front_img, target_h)
                back_resized = _resize_to_height(back_img, target_h)
                total_w = front_resized.width + back_resized.width
                combined = Image.new('RGB', (total_w, target_h), (255, 255, 255))
                combined.paste(front_resized, (0, 0))
                combined.paste(back_resized, (front_resized.width, 0))
                out = BytesIO()
                combined.save(out, format='PNG', optimize=True)
                encoded = base64.b64encode(out.getvalue()).decode('ascii')
                reservation.id_image_combined = f"data:image/png;base64,{encoded}"
                reservation.save(update_fields=['id_image_combined'])
        except Exception:
            pass

    # Get system settings
    system_settings = SystemSettings.load()

    context = {
        'invoice': invoice,
        'system_settings': system_settings,
    }

    return render(request, 'invoices/invoice_print_only.html', context)


@login_required
def invoice_receipt_print(request, pk):
    """
    Print Receipt Voucher (Sand Qabd)
    """
    if not request.user.check_permission('view_invoice'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    invoice = get_object_or_404(
        Invoice.objects.select_related('reservation', 'reservation__guest', 'reservation__room'),
        pk=pk
    )

    # Recalculate logic (same as auto_print)
    _recalculate_invoice_totals(invoice)
    
    # Get system settings
    system_settings = SystemSettings.load()

    # Determine WHICH payment to print
    # 1. If payment_id is passed in GET
    payment_id = request.GET.get('payment_id')
    payment_obj = None
    
    if payment_id:
        payment_obj = get_object_or_404(Payment, pk=payment_id, invoice=invoice)
    else:
        # 2. If no ID, but there are payments, maybe take the LATEST one?
        # Or just fallback to total "amount_paid" if no specific payment requested (Legacy/Snapshot behavior)
        last_payment = invoice.payments.order_by('-created_at').first()
        if last_payment:
            payment_obj = last_payment
    
    # If we found a specific transaction, we temporarily override invoice.amount_paid for the template
    # This is a bit of a hack for the template which reads invoice.amount_paid
    # A cleaner way would be to pass 'receipt_amount' to context
    
    receipt_amount = invoice.amount_paid # Default
    if payment_obj:
        receipt_amount = payment_obj.amount
    
    context = {
        'invoice': invoice,
        'system_settings': system_settings,
        'today': payment_obj.payment_date if payment_obj else timezone.localdate(),
        'receipt_amount': receipt_amount,
        'payment_obj': payment_obj,
    }

    return render(request, 'invoices/receipt_voucher.html', context)


