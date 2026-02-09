"""
Views for invoices app
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext as _
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.urls import reverse
from django.db import transaction
from django.http import HttpResponse
from django.template.loader import render_to_string
import base64
from io import BytesIO
from .models import Invoice, InvoiceEditLog
from core.models import SystemSettings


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
    List all invoices
    """
    if not request.user.check_permission('manage_invoices'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    invoices = Invoice.objects.select_related(
        'reservation', 'reservation__guest', 'reservation__room'
    ).prefetch_related('edit_logs').order_by('-invoice_date')

    invoice_number = request.GET.get('invoice_number', '').strip()
    id_number = request.GET.get('id_number', '').strip()
    date_str = request.GET.get('date', '').strip()

    if invoice_number:
        invoices = invoices.filter(invoice_number__icontains=invoice_number)

    if id_number:
        invoices = invoices.filter(reservation__guest__id_number__icontains=id_number)

    if date_str:
        try:
            invoices = invoices.filter(invoice_date=date_str)
        except (TypeError, ValueError):
            pass

    invoices = invoices.order_by('-invoice_date', '-invoice_number')

    context = {
        'invoices': invoices,
        'filter_invoice_number': invoice_number,
        'filter_id_number': id_number,
        'filter_date': date_str,
    }

    return render(request, 'invoices/list.html', context)


@login_required
def invoice_detail(request, pk):
    """
    Invoice detail view
    """
    if not request.user.check_permission('manage_invoices'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    invoice = get_object_or_404(
        Invoice.objects.select_related('reservation', 'reservation__guest').prefetch_related('edit_logs'),
        pk=pk
    )

    _recalculate_invoice_totals(invoice)

    context = {
        'invoice': invoice,
        'edit_logs': invoice.edit_logs.all(),
    }

    return render(request, 'invoices/detail.html', context)


@login_required
def invoice_settle(request, pk):
    """Settle an unpaid invoice (superuser only).

    When paid, we set invoice_date to today so it contributes to daily revenue.
    """

    if not request.user.check_permission('manage_invoices'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    if not request.user.is_superuser:
        messages.error(request, _('هذه العملية مسموحة لمدير النظام فقط'))
        return redirect('invoices:detail', pk=pk)

    invoice = get_object_or_404(
        Invoice.objects.select_related('reservation', 'reservation__guest', 'reservation__room'),
        pk=pk,
    )

    next_url = _get_safe_next_url(
        request,
        default=reverse('invoices:detail', kwargs={'pk': invoice.pk}),
    )
    today = timezone.localdate()

    if invoice.payment_method != Invoice.PAYMENT_METHOD_UNPAID:
        messages.info(request, _('هذه الفاتورة ليست غير مدفوعة'))
        return redirect(next_url)

    payment_choices = [
        (value, label)
        for (value, label) in Invoice.PAYMENT_METHOD_CHOICES
        if value != Invoice.PAYMENT_METHOD_UNPAID
    ]
    allowed_methods = {value for (value, _label) in payment_choices}

    if request.method == 'POST':
        new_method = (request.POST.get('payment_method') or '').strip()
        if new_method not in allowed_methods:
            messages.error(request, _('يرجى اختيار طريقة دفع صحيحة'))
        else:
            with transaction.atomic():
                invoice.payment_method = new_method
                invoice.invoice_date = today
                invoice.modified_by = request.user
                invoice.modified_at = timezone.now()
                invoice.save(update_fields=['payment_method', 'invoice_date', 'modified_by', 'modified_at'])

                settle_token = '[SETTLED_FROM_UNPAID]'
                InvoiceEditLog.objects.create(
                    invoice=invoice,
                    edited_by=request.user,
                    note=(
                        f"{settle_token} "
                        + (
                            _('تم دفع الفاتورة وتحويلها من غير مدفوع إلى %(method)s (وتسجيلها ضمن إيرادات اليوم)')
                            % {'method': dict(Invoice.PAYMENT_METHOD_CHOICES).get(new_method, new_method)}
                        )
                    ),
                )

            messages.success(request, _('تم الدفع بنجاح'))
            return redirect(next_url)

    context = {
        'invoice': invoice,
        'payment_choices': payment_choices,
        'today': today,
        'next_url': next_url,
    }
    return render(request, 'invoices/settle.html', context)


@login_required
def invoice_professional(request, pk):
    """
    Professional invoice view with all details
    """
    if not request.user.check_permission('manage_invoices'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    invoice = get_object_or_404(
        Invoice.objects.select_related(
            'reservation',
            'reservation__guest',
            'reservation__room',
            'reservation__room__building'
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
def invoice_pdf(request, pk):
    """
    Generate printable PDF invoice (HTML version for better Arabic support)
    """
    if not request.user.check_permission('manage_invoices'):
        messages.error(request, _('ليس لديك صلاحية للوصول إلى هذه الصفحة'))
        return redirect('core:dashboard')

    invoice = get_object_or_404(
        Invoice.objects.select_related(
            'reservation',
            'reservation__guest',
            'reservation__room',
            'reservation__room__building'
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
    if not request.user.check_permission('manage_invoices'):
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
                'reservation__room__building'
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
        check_out_label = check_out_dt.strftime('%d/%m/%Y %H:%M') if check_out_dt else invoice.reservation.check_out.strftime('%d/%m/%Y')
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

