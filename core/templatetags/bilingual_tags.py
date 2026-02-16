"""
Template tags for bilingual text display
"""
from django import template

register = template.Library()
from django.utils.safestring import mark_safe
from guests.models import Guest


@register.simple_tag
def bilingual(ar_text, en_text, inline=False):
    """
    Display bilingual text (Arabic and English)
    
    Usage:
        {% bilingual "النزلاء" "Guests" %}
        {% bilingual "لوحة التحكم" "Dashboard" inline=True %}
    """
    if inline:
        return f'{ar_text} | {en_text}'
    else:
        return f'<span class="bilingual-text"><span class="ar">{ar_text}</span><span class="en">{en_text}</span></span>'


@register.filter
def bilingual_inline(ar_text, en_text):
    """
    Display bilingual text inline
    
    Usage:
        {{ "النزلاء"|bilingual_inline:"Guests" }}
    """
    return f'{ar_text} | {en_text}'


@register.simple_tag(takes_context=True)
def bilingual_attr(context, obj, attr_base):
    """
    Return the object's attribute in the current language if available.

    Usage:
        {% bilingual_attr object "name" %}

    This will return `object.name_en` when the active language starts with 'en',
    otherwise it returns `object.name_ar`.
    """
    if obj is None:
        return ''
    request = context.get('request')
    lang = None
    if request is not None:
        lang = getattr(request, 'LANGUAGE_CODE', None)
    if not lang:
        lang = context.get('LANGUAGE_CODE', 'ar')

    field = f"{attr_base}_en" if str(lang).lower().startswith('en') else f"{attr_base}_ar"
    value = getattr(obj, field, '') or getattr(obj, f"{attr_base}_ar", '') or getattr(obj, f"{attr_base}_en", '')
    if not value:
        try:
            return str(obj)
        except Exception:
            return ''
    return value

@register.simple_tag(takes_context=True)
def localized_choice(context, value):
    """
    Takes a string like "Arabic / English" and returns the part matching the current language.
    Usage: {% localized_choice invoice.get_payment_method_display %}
    """
    if not value:
        return ''
    
    val_str = str(value)
    if '/' not in val_str:
        return val_str
        
    parts = val_str.split('/')
    if len(parts) < 2:
        return val_str
    
    ar_part = parts[0].strip()
    en_part = parts[1].strip()
    
    request = context.get('request')
    lang = None
    if request is not None:
        lang = getattr(request, 'LANGUAGE_CODE', None)
    if not lang:
        lang = context.get('LANGUAGE_CODE', 'ar')

    if str(lang).lower().startswith('en'):
        return en_part
    return ar_part


@register.filter
def nationality_label(value):
    """Return the bilingual label for a nationality code or value.

    If `value` matches one of the `Guest.NATIONALITY_CHOICES` codes, the
    corresponding label (e.g. 'السعودية / Saudi Arabia') is returned. If
    the value already appears to be a label, it is returned unchanged.
    """
    if not value:
        return ''
    # If value equals a code in choices, return its label
    try:
        for code, label in Guest.NATIONALITY_CHOICES:
            if str(value) == str(code):
                # label format: 'Arabic / English' -> return English part
                parts = label.split('/')
                return parts[-1].strip() if len(parts) > 1 else label
    except Exception:
        pass
    # If value already contains a slash, assume 'Arabic / English' and return English part
    try:
        if '/' in str(value):
            parts = str(value).split('/')
            return parts[-1].strip()
    except Exception:
        pass
    # Otherwise return the value as-is (likely already English)
    return value

@register.filter
def has_perm(user, perm_key):
    """
    Check if user has specific permission.
    Usage: {% if user|has_perm:'view_guest' %}
    """
    if hasattr(user, 'check_permission'):
        return user.check_permission(perm_key)
    return False

