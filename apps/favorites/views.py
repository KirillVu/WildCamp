from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils.http import url_has_allowed_host_and_scheme
from apps.products.models import Product
from .models import Favorite

@login_required
def favorites(request):
    items = Favorite.objects.filter(user=request.user).select_related("product__category")
    return render(request, "favorites/list.html", {"items": items})

@login_required
def toggle_favorite(request, product_id):
    if request.method == "POST":
        product = get_object_or_404(Product, pk=product_id, is_active=True)
        obj, created = Favorite.objects.get_or_create(user=request.user, product=product)
        if not created: obj.delete()
    # Возвращаем пользователя на прежнюю страницу, но только если адрес принадлежит нашему сайту
    # (защита от открытого перенаправления через подменённый заголовок Referer).
    back = request.META.get("HTTP_REFERER", "")
    if back and url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(back)
    return redirect("catalog")
