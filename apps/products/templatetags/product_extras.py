from decimal import Decimal, InvalidOperation

from django import template
from django.templatetags.static import static

register = template.Library()

# Соответствие слов в названии категории и файла иллюстрации
ART_BY_KEYWORD = (("палатк", "tents"), ("спальн", "sleeping"), ("рюкзак", "backpacks"),
                  ("посуд", "cooking"), ("освещ", "lighting"))


def art_name(category):
    name = (getattr(category, "name", "") or "").lower()
    for key, art in ART_BY_KEYWORD:
        if key in name:
            return art
    return "generic"


@register.simple_tag
def category_art(category):
    """Адрес иллюстрации для категории (запасной вариант, если у товара нет фото)."""
    return static(f"img/art/{art_name(category)}.svg")


@register.filter
def tint(value):
    """Номер оттенка фона (0–3), чтобы карточки с иллюстрациями не были одинаковыми."""
    try:
        return int(value) % 4
    except (TypeError, ValueError):
        return 0


@register.filter
def rub(value):
    """Цена в рублях с пробелом в разрядах: 8490.00 → «8 490 ₽», 99.5 → «99,50 ₽»."""
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return value
    amount = amount.quantize(Decimal("1")) if amount == amount.to_integral_value() else amount.quantize(Decimal("0.01"))
    text = f"{amount:,}".replace(",", "\u00a0").replace(".", ",")
    return f"{text}\u00a0₽"
