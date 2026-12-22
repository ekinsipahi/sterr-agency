from django import template

from apps.core import google

register = template.Library()


@register.filter
def open_to_google(alternates):
    """hreflang links without the pages kept out of Google."""
    return google.open_alternates(alternates)
