from django.contrib.auth.models import User
from django.test import TestCase

from apps.cart.models import Cart, CartItem
from apps.core.tests import make_product
from apps.products.models import Product
from .models import Order

FORM = {"full_name": "Иванова Анна Сергеевна", "phone": "+7 900 123-45-67", "email": "a@example.com",
        "delivery_address": "г. Ульяновск, ул. Лесная, д. 1", "delivery_method": "Курьер",
        "payment_method": "При получении", "agree": "on"}


class AccessControlTests(TestCase):
    def test_guest_is_redirected_from_private_pages(self):
        for url in ("/cart/", "/checkout/", "/orders/", "/profile/", "/favorites/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertTrue(response.url.startswith("/login/?next="), url)

    def test_user_cannot_open_foreign_order(self):
        owner = User.objects.create_user("owner", password="StrongPass12345!")
        other = User.objects.create_user("other", password="StrongPass12345!")
        order = Order.objects.create(user=owner, full_name="A B", phone="+79001234567", email="o@example.com",
                                     delivery_address="Адрес доставки 1", delivery_method="x", payment_method="y", total_price=1)
        self.client.force_login(other)
        self.assertEqual(self.client.get(f"/orders/{order.pk}/").status_code, 404)
        self.client.force_login(owner)
        self.assertEqual(self.client.get(f"/orders/{order.pk}/").status_code, 200)

    def test_user_cannot_change_foreign_cart_item(self):
        owner = User.objects.create_user("owner", password="StrongPass12345!")
        other = User.objects.create_user("other", password="StrongPass12345!")
        item = CartItem.objects.create(cart=Cart.objects.create(user=owner), product=make_product(), quantity=1)
        self.client.force_login(other)
        self.assertEqual(self.client.post(f"/cart/remove/{item.pk}/").status_code, 404)
        self.assertTrue(CartItem.objects.filter(pk=item.pk).exists())


class CheckoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("buyer", password="StrongPass12345!")
        self.client.force_login(self.user)
        self.cart = Cart.objects.create(user=self.user)

    def test_successful_order_reduces_stock_and_clears_cart(self):
        product = make_product(stock=5)
        CartItem.objects.create(cart=self.cart, product=product, quantity=2)
        response = self.client.post("/checkout/", FORM)
        order = Order.objects.get()
        self.assertRedirects(response, f"/orders/{order.pk}/")
        product.refresh_from_db()
        self.assertEqual(product.stock, 3)
        self.assertEqual(order.total_price, 2000)
        self.assertEqual(order.items.get().price, product.price)
        self.assertFalse(self.cart.items.exists())

    def test_order_keeps_price_at_purchase_time(self):
        product = make_product(price="1000.00")
        CartItem.objects.create(cart=self.cart, product=product, quantity=1)
        self.client.post("/checkout/", FORM)
        product.price = 5000
        product.save()
        self.assertEqual(Order.objects.get().items.get().price, 1000)

    def test_hidden_product_does_not_crash_checkout(self):
        product = make_product(stock=5)
        CartItem.objects.create(cart=self.cart, product=product, quantity=1)
        product.is_active = False
        product.save()
        response = self.client.post("/checkout/", FORM)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "больше недоступен")
        self.assertFalse(Order.objects.exists())

    def test_insufficient_stock_rolls_back_everything(self):
        first = make_product(name="Первый", slug="first", stock=5)
        second = make_product(name="Второй", slug="second", stock=1)
        CartItem.objects.create(cart=self.cart, product=first, quantity=2)
        CartItem.objects.create(cart=self.cart, product=second, quantity=3)
        self.client.post("/checkout/", FORM)
        self.assertFalse(Order.objects.exists())
        self.assertEqual(Product.objects.get(pk=first.pk).stock, 5)
        self.assertEqual(self.cart.items.count(), 2)

    def test_consent_is_required(self):
        CartItem.objects.create(cart=self.cart, product=make_product(), quantity=1)
        data = {k: v for k, v in FORM.items() if k != "agree"}
        self.client.post("/checkout/", data)
        self.assertFalse(Order.objects.exists())

    def test_invalid_phone_is_rejected(self):
        CartItem.objects.create(cart=self.cart, product=make_product(), quantity=1)
        response = self.client.post("/checkout/", dict(FORM, phone="abc"))
        self.assertFalse(Order.objects.exists())
        self.assertContains(response, "Введите телефон")

    def test_empty_cart_cannot_be_ordered(self):
        self.client.post("/checkout/", FORM)
        self.assertFalse(Order.objects.exists())
