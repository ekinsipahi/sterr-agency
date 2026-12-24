from django import template

from apps.core import google

register = template.Library()


@register.filter
def open_to_google(alternates):
    """hreflang links without the pages kept out of Google."""
    return google.open_alternates(alternates)


@register.filter
def kept_out_of_google(path):
    """Whether this page is kept out of Google today: a link to it then goes to the section that carries its subject."""
    return google.closed(path)
