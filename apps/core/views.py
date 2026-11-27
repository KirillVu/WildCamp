from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET

from apps.products.models import Product, Category
from . import design
from .seo import SITE_NAME, PRIVATE_PREFIXES, base_url, build_seo, to_ld_json


def home(request):
    products = Product.objects.filter(is_active=True).select_related("category").order_by("-created_at")[:8]
    categories = Category.objects.filter(is_active=True)[:8]
    root = base_url(request)
    ld = [
        {"@context": "https://schema.org", "@type": "Organization", "name": SITE_NAME, "url": root + "/"},
        {"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": root + "/",
         "potentialAction": {"@type": "SearchAction", "target": root + "/catalog/?q={search_term_string}",
                             "query-input": "required name=search_term_string"}},
    ]
    seo = build_seo(request, json_ld=to_ld_json(ld))
    return render(request, "core/home.html", {"products": products, "categories": categories, "seo": seo})


def _page(request, template, title, description):
    seo = build_seo(request, title=f"{title} — {SITE_NAME}", description=description)
    return render(request, template, {"seo": seo, "page_title": title})


def about(request):
    return _page(request, "core/about.html", "О магазине",
                 "WILD CAMP — магазин снаряжения для кемпинга и походов: как мы подбираем ассортимент и чем можем помочь.")


def contacts(request):
    return _page(request, "core/contacts.html", "Контакты",
                 "Контакты магазина WILD CAMP: телефон, электронная почта, адрес и режим работы.")


def delivery(request):
    return _page(request, "core/delivery.html", "Доставка и возврат",
                 "Способы и сроки доставки заказов WILD CAMP, условия оплаты и возврата товара.")


def privacy(request):
    return _page(request, "core/privacy.html", "Политика конфиденциальности",
                 "Как WILD CAMP обрабатывает и защищает персональные данные покупателей.")


def offer(request):
    return _page(request, "core/offer.html", "Публичная оферта",
                 "Публичная оферта интернет-магазина WILD CAMP: условия оформления и исполнения заказов.")


@require_GET
@cache_control(max_age=3600)
def robots_txt(request):
    """Файл robots.txt: закрывает личные страницы от индексации и указывает карту сайта."""
    lines = ["User-agent: *"] + [f"Disallow: {prefix}" for prefix in PRIVATE_PREFIXES]
    lines += ["Allow: /", "", f"Sitemap: {base_url(request)}{reverse('sitemap')}"]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


@require_GET
def health(request):
    """Проверка работоспособности: отвечает 200, если приложение запущено и база данных доступна."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"status": "error", "database": "unavailable"}, status=503)
    return JsonResponse({"status": "ok", "database": "ok"})


def brand(request):
    """Страница фирменного стиля: логотип, цвета с проверкой контрастности, типографика и компоненты."""
    seo = build_seo(request, title=f"Фирменный стиль — {SITE_NAME}",
                    description="Фирменный стиль WILD CAMP: логотип, цветовая палитра, типографика и элементы интерфейса.",
                    robots="noindex, follow")
    return render(request, "core/brand.html", {
        "seo": seo,
        "palette": design.palette_rows(design.PALETTE),
        "palette_dark": design.palette_rows(design.PALETTE_DARK),
        "contrast": design.contrast_rows(),
        "type_scale": design.TYPE_SCALE,
    })
