import re
from django import template
from django.urls import reverse, NoReverseMatch
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


def _root_of(item):
    root = item
    for _ in range(10):
        if getattr(root, 'parent_id', None) and root.parent is not None:
            root = root.parent
        else:
            break
    return root


def _thread_map(root):
    """Maps lowercase display names and usernames in this thread to the real username."""
    display = {}
    usernames = {}
    users = [root.user] + [r.user for r in root.replies.select_related('user__profile')]
    for user in users:
        if user is None:
            continue
        usernames[user.username.lower()] = user.username
        profile = getattr(user, 'profile', None)
        if profile is not None:
            first = (profile.first_name or '').strip()
            last = (profile.last_name or '').strip()
            full = f"{first} {last}".strip()
            if full:
                display.setdefault(full.lower(), user.username)
    merged = dict(display)
    merged.update(usernames)  # a username always wins over a display name
    return merged


@register.simple_tag(takes_context=True)
def comment_text(context, item, root=None):
    body = item.body or ''
    if '@' not in body:
        return escape(body)

    thread_root = _root_of(root or item)

    cache = context.render_context.get('_mention_maps')
    if cache is None:
        cache = {}
        context.render_context['_mention_maps'] = cache
    if thread_root.pk not in cache:
        cache[thread_root.pk] = _thread_map(thread_root)

    mapping = cache[thread_root.pk]
    if not mapping:
        return escape(body)

    names = sorted(mapping.keys(), key=len, reverse=True)
    pattern = re.compile(
        r'(?<!\w)@(?:' + '|'.join(re.escape(n) for n in names) + r')(?!\w)',
        re.IGNORECASE,
    )

    out = []
    last = 0
    for m in pattern.finditer(body):
        out.append(escape(body[last:m.start()]))
        username = mapping.get(m.group(0)[1:].lower())
        url = ''
        if username:
            try:
                url = reverse('profile', args=[username])
            except NoReverseMatch:
                url = ''
        out.append('<span class="mention-link" data-url="' + escape(url) + '">' + escape(m.group(0)) + '</span>')
        last = m.end()
    out.append(escape(body[last:]))
    return mark_safe(''.join(out))

@register.filter
def liked_by(comment, user):
    if not user or not getattr(user, 'is_authenticated', False):
        return False
    try:
        return comment.likes.filter(user=user).exists()
    except Exception:
        try:
            return comment.likes.filter(pk=user.pk).exists()
        except Exception:
            return False