import re
import shutil
import tempfile
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from apps.cart.models import Cart, CartItem
from apps.core import design
from apps.orders.models import Order
from apps.products.models import Category, Product
from apps.products.templatetags.product_extras import art_name, rub, tint

from .tests import make_product


class PaletteTests(TestCase):
    def test_all_text_pairs_meet_wcag_aa(self):
        for row in design.contrast_rows():
            self.assertTrue(row["aa"], f"{row['label']}: контраст {row['ratio']} ниже 4,5")

    def test_contrast_ratio_known_values(self):
        self.assertAlmostEqual(design.contrast_ratio("#000000", "#ffffff"), 21.0, places=1)
        self.assertAlmostEqual(design.contrast_ratio("#ffffff", "#ffffff"), 1.0, places=2)

    def test_css_tokens_match_palette(self):
        css = Path(settings.BASE_DIR, "static/css/style.css").read_text(encoding="utf-8").lower()
        for name, token, hex_color, usage in design.PALETTE:
            self.assertIn(f"{token}: {hex_color}", css, f"{token} не совпадает с палитрой")


class AssetTests(TestCase):
    def test_illustrations_and_logos_exist(self):
        for name in ("tents", "sleeping", "backpacks", "cooking", "lighting", "generic", "hero"):
            self.assertTrue(Path(settings.BASE_DIR, f"static/img/art/{name}.svg").exists(), name)
        for name in ("logo-full", "logo-full-light", "logo-icon"):
            self.assertTrue(Path(settings.BASE_DIR, f"static/img/logo/{name}.svg").exists(), name)

    def test_no_external_images_in_css(self):
        css = Path(settings.BASE_DIR, "static/css/style.css").read_text(encoding="utf-8")
        self.assertNotIn("unsplash", css)
        self.assertNotRegex(css, r"url\(['\"]?https?://")

    def test_templates_have_no_inline_styles_or_scripts(self):
        """Политика CSP запрещает встроенные стили и скрипты, поэтому в шаблонах их быть не должно."""
        for path in Path(settings.BASE_DIR, "templates").rglob("*.html"):
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"\sstyle=\"", str(path))
            self.assertNotRegex(text, r"\son(click|submit|load|change)=", str(path))
            for tag in re.findall(r"<script\b[^>]*>", text):
                self.assertTrue("src=" in tag or "application/ld+json" in tag, f"{path}: встроенный скрипт {tag}")


class FilterTests(TestCase):
    def test_rub_formatting(self):
        self.assertEqual(rub("8490.00"), "8\u00a0490\u00a0₽")
        self.assertEqual(rub(99.5), "99,50\u00a0₽")
        self.assertEqual(rub(0), "0\u00a0₽")
        self.assertEqual(rub("abc"), "abc")

    def test_tint_range(self):
        self.assertEqual({tint(i) for i in range(20)}, {0, 1, 2, 3})
        self.assertEqual(tint(None), 0)

    def test_category_art_mapping(self):
        mapping = {"Палатки и тенты": "tents", "Спальные мешки": "sleeping", "Рюкзаки и сумки": "backpacks",
                   "Посуда и приготовление": "cooking", "Освещение и инструменты": "lighting", "Другое": "generic"}
        for name, art in mapping.items():
            self.assertEqual(art_name(Category(name=name)), art)

    def test_product_card_shows_illustration_and_formatted_price(self):
        make_product(price="8490.00", stock=2)
        html = self.client.get("/catalog/").content.decode()
        self.assertIn("img/art/tents.svg", html)
        self.assertIn("8\u00a0490\u00a0₽", html)
        self.assertIn("Осталось 2", html)


class ImageOptimizationTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)

    def _png(self, size=(3200, 2400)):
        buffer = BytesIO()
        Image.effect_noise(size, 40).convert("RGB").save(buffer, "PNG")
        return SimpleUploadedFile("photo.png", buffer.getvalue(), content_type="image/png")

    def test_upload_is_resized_and_converted_to_webp(self):
        with override_settings(MEDIA_ROOT=self.media):
            product = make_product()
            upload = self._png()
            original_size = upload.size
            product.image = upload
            product.save()
            self.assertTrue(product.image.name.endswith(".webp"))
            with Image.open(product.image.path) as saved:
                self.assertEqual(saved.format, "WEBP")
                self.assertLessEqual(max(saved.size), 1600)
            self.assertLess(Path(product.image.path).stat().st_size, original_size)

    def test_saving_again_does_not_reprocess(self):
        with override_settings(MEDIA_ROOT=self.media):
            product = make_product()
            product.image = self._png((800, 600))
            product.save()
            name = product.image.name
            product.save()
            self.assertEqual(product.image.name, name)

    def test_broken_file_is_not_converted(self):
        with override_settings(MEDIA_ROOT=self.media):
            product = make_product()
            product.image = SimpleUploadedFile("fake.png", b"not an image", content_type="image/png")
            product.save()
            self.assertTrue(product.image.name.endswith(".png"))


class ProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("anna", password="StrongPass12345!", first_name="Анна", email="anna@example.com")
        self.client.force_login(self.user)

    def test_profile_shows_stats_and_recent_orders(self):
        Order.objects.create(user=self.user, full_name="Анна И", phone="+79001234567", email="a@e.ru", delivery_address="Адрес дом 1",
                             delivery_method="x", payment_method="y", total_price=1500)
        Order.objects.create(user=self.user, full_name="Анна И", phone="+79001234567", email="a@e.ru", delivery_address="Адрес дом 1",
                             delivery_method="x", payment_method="y", total_price=9999, status=Order.Status.CANCELLED)
        html = self.client.get("/profile/").content.decode()
        self.assertIn("Привет, Анна!", html)
        self.assertIn("1\u00a0500\u00a0₽", html)          # отменённый заказ в сумму не входит
        self.assertNotIn("11\u00a0499", html)
        self.assertIn("badge-new", html)
        self.assertIn(">А<", html)                          # аватар с инициалом

    def test_empty_profile_shows_hint(self):
        self.assertContains(self.client.get("/profile/"), "Заказов пока нет")

    def test_profile_edit_saves_data(self):
        response = self.client.post("/profile/edit/", {"first_name": "Анастасия", "email": "new@example.com"})
        self.assertRedirects(response, "/profile/")
        self.user.refresh_from_db()
        self.assertEqual((self.user.first_name, self.user.email), ("Анастасия", "new@example.com"))

    def test_profile_edit_rejects_foreign_email(self):
        User.objects.create_user("boris", email="boris@example.com", password="x" * 12)
        response = self.client.post("/profile/edit/", {"first_name": "Анна", "email": "BORIS@example.com"})
        self.assertContains(response, "уже используется")
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "anna@example.com")

    def test_password_change(self):
        response = self.client.post("/profile/password/", {"old_password": "StrongPass12345!",
                                                           "new_password1": "NewStrongPass2026!", "new_password2": "NewStrongPass2026!"})
        self.assertRedirects(response, "/profile/")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPass2026!"))

    def test_password_change_rejects_weak_password(self):
        self.client.post("/profile/password/", {"old_password": "StrongPass12345!", "new_password1": "12345678", "new_password2": "12345678"})
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("StrongPass12345!"))

    def test_new_private_pages_require_login_and_are_noindex(self):
        self.client.logout()
        for url in ("/profile/edit/", "/profile/password/"):
            self.assertEqual(self.client.get(url).status_code, 302, url)
        self.client.force_login(self.user)
        self.assertIn("noindex", self.client.get("/profile/edit/").content.decode())


class CartBadgeTests(TestCase):
    def test_badge_shows_total_quantity(self):
        user = User.objects.create_user("u", password="StrongPass12345!")
        cart = Cart.objects.create(user=user)
        CartItem.objects.create(cart=cart, product=make_product(), quantity=2)
        CartItem.objects.create(cart=cart, product=make_product(name="Второй", slug="vtoroj"), quantity=3)
        self.client.force_login(user)
        html = self.client.get("/").content.decode()
        self.assertIn('class="count-badge" aria-label="Товаров в корзине: 5"', html)

    def test_guest_has_no_badge(self):
        self.assertNotIn("count-badge", self.client.get("/").content.decode())


class BrandPageTests(TestCase):
    def test_brand_page_lists_palette_and_contrast(self):
        html = self.client.get("/brand/").content.decode()
        for token in ("#263d32", "#d98242", "Manrope", "WCAG"):
            self.assertIn(token, html)
        self.assertIn("noindex", html)
        self.assertEqual(html.count("badge badge-ok"), sum(1 for r in design.contrast_rows() if r["aa"]) + sum(1 for r in design.contrast_rows() if r["aaa"]))

    def test_mobile_tabbar_and_theme_toggle_present(self):
        html = self.client.get("/").content.decode()
        self.assertIn('class="tabbar"', html)
        self.assertIn('class="icon-btn theme-toggle"', html)
        self.assertIn("theme-init.js", html)
