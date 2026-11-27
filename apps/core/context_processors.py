from django.conf import settings
from django.db.models import Sum

from .seo import SITE_NAME, base_url, build_seo


def site(request):
    """Данные, доступные во всех шаблонах: SEO по умолчанию, счётчики и коды подтверждения."""
    cart_count = 0
    if request.user.is_authenticated:
        from apps.cart.models import CartItem
        cart_count = CartItem.objects.filter(cart__user=request.user).aggregate(n=Sum("quantity"))["n"] or 0
    return {
        "cart_count": cart_count,
        "seo": build_seo(request),
        "site_name": SITE_NAME,
        "site_url": base_url(request),
        "YANDEX_METRIKA_ID": settings.YANDEX_METRIKA_ID,
        "YANDEX_VERIFICATION": settings.YANDEX_VERIFICATION,
        "GOOGLE_VERIFICATION": settings.GOOGLE_VERIFICATION,
    }
