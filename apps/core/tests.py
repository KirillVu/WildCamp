from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from apps.products.models import Category, Product


def make_product(name="Палатка Test", slug="palatka-test", price="1000.00", stock=5, active=True):
    category, _ = Category.objects.get_or_create(name="Палатки и тенты")
    return Product.objects.create(category=category, name=name, slug=slug, short_description="Тестовый товар",
                                  price=Decimal(price), stock=stock, is_active=active)


class SeoTests(TestCase):
    def setUp(self):
        self.product = make_product()

    def test_robots_txt_closes_private_pages_and_points_to_sitemap(self):
        body = self.client.get("/robots.txt").content.decode()
        for path in ("/cart/", "/checkout/", "/orders/", "/profile/", "/admin/"):
            self.assertIn(f"Disallow: {path}", body)
        self.assertIn("Sitemap: http://testserver/sitemap.xml", body)

    def test_sitemap_contains_public_pages_only(self):
        xml = self.client.get("/sitemap.xml").content.decode()
        self.assertIn("http://testserver/product/palatka-test/", xml)
        self.assertIn("http://testserver/catalog/", xml)
        self.assertNotIn("/cart/", xml)
        self.assertNotIn("/profile/", xml)

    def test_hidden_product_is_not_in_sitemap(self):
        make_product(name="Скрытый", slug="skrytyj", active=False)
        self.assertNotIn("skrytyj", self.client.get("/sitemap.xml").content.decode())

    def test_private_pages_are_noindex(self):
        self.assertIn('content="noindex, nofollow"', self.client.get("/login/").content.decode())
        self.assertIn('content="index, follow"', self.client.get("/").content.decode())

    def test_product_page_has_structured_data_and_canonical(self):
        html = self.client.get("/product/palatka-test/").content.decode()
        self.assertIn('application/ld+json', html)
        self.assertIn('"@type": "Product"', html)
        self.assertIn('"priceCurrency": "RUB"', html)
        self.assertIn('rel="canonical" href="http://testserver/product/palatka-test/"', html)
        self.assertIn("BreadcrumbList", html)

    def test_json_ld_cannot_break_out_of_script_tag(self):
        make_product(name="</script><script>alert(1)</script>", slug="xss-test")
        html = self.client.get("/product/xss-test/").content.decode()
        ld = html.split('application/ld+json">')[1].split("</script>")[0]
        self.assertNotIn("<script", ld)

    def test_home_has_organization_markup(self):
        html = self.client.get("/").content.decode()
        self.assertIn('"@type": "Organization"', html)
        self.assertIn("SearchAction", html)

    def test_legal_and_info_pages_open(self):
        for name in ("about", "contacts", "delivery", "privacy", "offer"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)


class SecurityHeaderTests(TestCase):
    def test_csp_is_set_on_site_pages(self):
        csp = self.client.get("/").headers["Content-Security-Policy"]
        self.assertIn("default-src 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertIn("object-src 'none'", csp)

    def test_admin_is_excluded_from_csp(self):
        self.assertNotIn("Content-Security-Policy", self.client.get("/admin/login/").headers)

    def test_permissions_policy_and_basic_headers(self):
        response = self.client.get("/")
        self.assertIn("camera=()", response.headers["Permissions-Policy"])
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")

    def test_session_cookie_is_httponly(self):
        User.objects.create_user("u1", password="StrongPass12345!")
        self.client.post("/login/", {"username": "u1", "password": "StrongPass12345!"})
        self.assertTrue(self.client.cookies["sessionid"]["httponly"])


class AvailabilityTests(TestCase):
    def test_health_endpoint(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})

    def test_custom_404_page(self):
        response = self.client.get("/net-takoj-stranicy/")
        self.assertEqual(response.status_code, 404)
        self.assertIn("Страница не найдена", response.content.decode())

    def test_gzip_compression(self):
        for i in range(12):
            make_product(name=f"Товар {i}", slug=f"tovar-{i}")
        response = self.client.get("/catalog/", HTTP_ACCEPT_ENCODING="gzip")
        self.assertEqual(response.headers.get("Content-Encoding"), "gzip")
