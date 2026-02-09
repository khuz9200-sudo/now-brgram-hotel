"""Compatibility shims for running this project on newer Python versions.

NOTE:
This project currently pins Django to < 5.0 (see requirements.txt). Django 4.2
doesn't officially support Python 3.14, and Python 3.14 changes the behavior of
copy.copy(super()) such that Django's BaseContext.__copy__ can break.

The preferred fix is to run a supported Python version for Django 4.2 (e.g.
Python 3.10–3.12) or upgrade Django to a version that supports your Python.

This module provides a small runtime patch to keep Django admin/template
rendering working in environments where that mismatch exists.
"""

from __future__ import annotations


def patch_django_template_basecontext_copy() -> bool:
    """Patch django.template.context.BaseContext.__copy__ for Python 3.14 + Django 4.2.

    Returns True if the patch was applied, False otherwise.
    """

    import sys

    # Only needed for Python 3.14+ with older Django.
    if sys.version_info < (3, 14):
        return False

    try:
        from django.template.context import BaseContext
    except Exception:
        return False

    def _safe_basecontext_copy(self):  # noqa: D401
        # Create an instance without calling __init__ (important for Context/RequestContext).
        duplicate = self.__class__.__new__(self.__class__)

        # Shallow-copy instance attributes when available.
        if hasattr(self, "__dict__") and hasattr(duplicate, "__dict__"):
            duplicate.__dict__.update(self.__dict__)

        # Ensure 'dicts' is a new list object.
        duplicate.dicts = self.dicts[:]
        return duplicate

    # Avoid re-patching if already applied.
    if getattr(BaseContext.__copy__, "__name__", "") == _safe_basecontext_copy.__name__:
        return False

    BaseContext.__copy__ = _safe_basecontext_copy
    return True
