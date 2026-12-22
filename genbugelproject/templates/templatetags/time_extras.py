from django import template
from django.utils import timezone

register = template.Library()


@register.filter
def short_ago(value):
    if not value:
        return ''
    seconds = max(0, int((timezone.now() - value).total_seconds()))
    if seconds < 60:
        return 'now'
    minutes = seconds // 60
    if minutes < 60:
        return f'{minutes}m'
    hours = minutes // 60
    if hours < 24:
        return f'{hours}h'
    days = hours // 24
    if days < 7:
        return f'{days}d'
    return f'{days // 7}w'
