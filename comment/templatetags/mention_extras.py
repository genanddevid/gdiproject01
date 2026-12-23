import re
from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


def _names_for(user):
    names = set()
    if user is None:
        return names
    username = (getattr(user, 'username', '') or '').strip()
    if username:
        names.add(username)
    profile = getattr(user, 'profile', None)
    if profile is not None:
        first = (profile.first_name or '').strip()
        last = (profile.last_name or '').strip()
        full = f"{first} {last}".strip()
        if full:
            names.add(full)
    return names


def _thread_names(root):
    names = _names_for(root.user)
    for reply in root.replies.select_related('user__profile'):
        names |= _names_for(reply.user)
    return names


@register.simple_tag(takes_context=True)
def comment_text(context, item, root):
    body = item.body or ''
    if '@' not in body:
        return escape(body)

    cache = context.render_context.get('_mention_names')
    if cache is None:
        cache = {}
        context.render_context['_mention_names'] = cache
    if root.pk not in cache:
        cache[root.pk] = _thread_names(root)

    names = sorted(cache[root.pk], key=len, reverse=True)
    if not names:
        return escape(body)

    pattern = re.compile(
        r'(?<!\w)@(?:' + '|'.join(re.escape(n) for n in names) + r')(?!\w)',
        re.IGNORECASE,
    )
    out = []
    last = 0
    for m in pattern.finditer(body):
        out.append(escape(body[last:m.start()]))
        out.append('<span style="color:#0d5cab;">' + escape(m.group(0)) + '</span>')
        last = m.end()
    out.append(escape(body[last:]))
    return mark_safe(''.join(out))
