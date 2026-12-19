"""Small display-only helpers; status and access logic stay in services."""
from django import template
register=template.Library()
@register.filter
def human(value):
    return str(value).replace('_',' ').capitalize()
