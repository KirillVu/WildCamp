from django.conf import settings


def build_csp():
    """Политика Content-Security-Policy: разрешает только свои скрипты и нужные внешние ресурсы."""
    script = ["'self'"]
    img = ["'self'", "data:"]
    connect = ["'self'"]
    if settings.YANDEX_METRIKA_ID:
        script += ["https://mc.yandex.ru", "https://mc.yandex.com"]
        img += ["https://mc.yandex.ru", "https://mc.yandex.com"]
        connect += ["https://mc.yandex.ru", "https://mc.yandex.com", "wss://mc.yandex.ru"]
    parts = {
        "default-src": ["'self'"],
        "script-src": script,
        "style-src": ["'self'", "https://fonts.googleapis.com"],
        "font-src": ["https://fonts.gstatic.com"],
        "img-src": img,
        "connect-src": connect,
        "frame-ancestors": ["'none'"],
        "base-uri": ["'self'"],
        "form-action": ["'self'"],
        "object-src": ["'none'"],
    }
    return "; ".join(f"{name} {' '.join(values)}" for name, values in parts.items())


class SecurityHeadersMiddleware:
    """Добавляет к ответам заголовки CSP и Permissions-Policy (панель администратора не затрагивается)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not request.path.startswith("/admin/"):
            response.headers.setdefault("Content-Security-Policy", build_csp())
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
        return response
