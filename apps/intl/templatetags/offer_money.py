"""{{ text|money:p.plan }}: the text, escaped, with the plan's price in a span the currency switch can change
(£599 ↔ $749 on the UK trades page)."""
from django import template
from django.utils.html import conditional_escape, format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def money(value, plan):
    text = conditional_escape(value)
    if not plan or not plan.get("price_usd"):
        return text
    span = format_html('<span class="px" data-gbp="{}" data-usd="{}">{}</span>', plan["price"], plan["price_usd"], plan["price"])
    return mark_safe(str(text).replace(str(conditional_escape(plan["price"])), span))
