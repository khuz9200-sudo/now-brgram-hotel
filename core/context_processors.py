"""
Context processors for templates
"""
from core.models import SystemSettings


def settings_context(request):
    """
    Add system settings to all templates
    """
    try:
        settings = SystemSettings.load()
    except Exception:
        settings = None
    
    return {
        'system_settings': settings,
    }

