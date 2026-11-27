import json

from django.conf import settings
from django.templatetags.static import static
from django.utils.safestring import mark_safe

SITE_NAME = "WILD CAMP"
DEFAULT_TITLE = "WILD CAMP — снаряжение для кемпинга и походов"
DEFAULT_DESCRIPTION = (
    "Интернет-магазин WILD CAMP: палатки, спальные мешки, рюкзаки, посуда и инструменты "
    "для кемпинга и походов. Подробные характеристики, наличие на складе, оформление заказа онлайн."
)
# Страницы личного кабинета и служебные страницы не должны попадать в поисковую выдачу.
PRIVATE_PREFIXES = ("/cart/", "/checkout/", "/orders/", "/profile/", "/favorites/",
                    "/login/", "/register/", "/logout/", "/admin/", "/health/")


def base_url(request):
    """Адрес сайта: из настройки SITE_URL или из текущего запроса."""
    return settings.SITE_URL or f"{request.scheme}://{request.get_host()}"


def to_ld_json(data):
    """Безопасно превращает данные в JSON для вставки в <script type="application/ld+json">."""
    text = json.dumps(data, ensure_ascii=False)
    return mark_safe(text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))


def build_seo(request, **overrides):
    """Набор SEO-данных страницы: заголовок, описание, canonical, robots, Open Graph и микроразметка."""
    robots = "noindex, nofollow" if request.path.startswith(PRIVATE_PREFIXES) else "index, follow"
    seo = {
        "title": DEFAULT_TITLE,
        "description": DEFAULT_DESCRIPTION,
        "canonical": base_url(request) + request.path,
        "robots": robots,
        "og_type": "website",
        "image": base_url(request) + static("img/og-cover.png"),
        "json_ld": "",
    }
    seo.update({key: value for key, value in overrides.items() if value is not None})
    return seo
