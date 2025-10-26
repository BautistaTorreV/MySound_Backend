from django.conf import settings
from django.templatetags.static import static

def get_media_url(path):
    if not path:
        return None
    if path.startswith(('http://', 'https://', '/')):
        return path
    return f'{settings.MEDIA_URL}{path}'

def get_static_url(path):
    if not path:
        return None
    if path.startswith(('http://', 'https://', '/')):
        return path
    return static(path)

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip