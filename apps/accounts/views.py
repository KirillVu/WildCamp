import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Sum
from django.urls import reverse_lazy
from django.core.cache import cache
from django.shortcuts import render, redirect

from apps.favorites.models import Favorite
from apps.orders.models import Order

from .forms import ProfileForm, RegisterForm

security_log = logging.getLogger("wildcamp.security")


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("home")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    """Личный кабинет: сводка по заказам, избранному и быстрые действия."""
    orders = Order.objects.filter(user=request.user)
    spent = orders.exclude(status=Order.Status.CANCELLED).aggregate(total=Sum("total_price"))["total"] or 0
    user = request.user
    context = {
        "initial": (user.first_name or user.username)[:1].upper(),
        "orders_count": orders.count(),
        "spent": spent,
        "favorites_count": Favorite.objects.filter(user=user).count(),
        "recent_orders": orders[:3],
    }
    return render(request, "accounts/profile.html", context)


@login_required
def profile_edit(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Данные профиля сохранены.")
        return redirect("profile")
    return render(request, "accounts/profile_edit.html", {"form": form})


class PasswordChange(SuccessMessageMixin, PasswordChangeView):
    """Смена пароля с проверкой надёжности нового пароля."""

    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("profile")
    success_message = "Пароль изменён."


class ThrottledLoginView(LoginView):
    """Вход с ограничением числа неудачных попыток (защита от подбора пароля)."""

    template_name = "accounts/login.html"

    def _key(self):
        ip = self.request.META.get("REMOTE_ADDR", "")
        username = (self.request.POST.get("username") or "").strip().lower()[:150]
        return f"login-fail:{ip}:{username}"

    def post(self, request, *args, **kwargs):
        if cache.get(self._key(), 0) >= settings.LOGIN_MAX_ATTEMPTS:
            security_log.warning("Вход заблокирован после серии неудачных попыток: %s", self._key())
            messages.error(request, "Слишком много неудачных попыток входа. Повторите через 15 минут.")
            form = self.get_form_class()(request=request)
            return self.render_to_response(self.get_context_data(form=form), status=429)
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        key = self._key()
        cache.add(key, 0, settings.LOGIN_LOCK_SECONDS)   # счётчик живёт 15 минут с первой ошибки
        try:
            cache.incr(key)
        except ValueError:
            cache.set(key, 1, settings.LOGIN_LOCK_SECONDS)
        return super().form_invalid(form)

    def form_valid(self, form):
        cache.delete(self._key())
        return super().form_valid(form)
