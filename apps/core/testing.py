"""Helpers for tests."""
from contextlib import contextmanager
from unittest import mock

from django.core.cache import cache

from . import google


@contextmanager
def closing():
    """The rule of 2026-12-22 switched on for a test: pages kept out of Google (apps/core/google.py)."""
    cache.clear()       # the sitemaps are cached for an hour
    with mock.patch.object(google, "CLOSING", True):
        yield
    cache.clear()
