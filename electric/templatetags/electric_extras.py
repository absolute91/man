from django import template

from electric.stats import build_stats

register = template.Library()


@register.simple_tag
def get_dashboard_stats():
    return build_stats()
