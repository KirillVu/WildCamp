from django.test import TestCase

from apps.core.tests import make_product
from .models import Product


class CatalogTests(TestCase):
    def setUp(self):
        for i in range(15):
            make_product(name=f"Товар {i}", slug=f"tovar-{i}", price=str(100 + i), stock=0 if i == 0 else 3)

    def test_pagination_keeps_filters_in_links(self):
        html = self.client.get("/catalog/?sort=price&page=1").content.decode()
        self.assertIn("page=2", html)
        self.assertIn("sort=price", html)

    def test_second_page_has_own_title_and_canonical(self):
        html = self.client.get("/catalog/?page=2").content.decode()
        self.assertIn("страница 2", html)
        self.assertIn('rel="canonical" href="http://testserver/catalog/?page=2"', html)

    def test_filtered_pages_are_noindex_with_clean_canonical(self):
        html = self.client.get("/catalog/?q=товар&sort=price").content.decode()
        self.assertIn('content="noindex, follow"', html)
        self.assertIn('rel="canonical" href="http://testserver/catalog/"', html)

    def test_plain_catalog_is_indexed(self):
        self.assertIn('content="index, follow"', self.client.get("/catalog/").content.decode())

    def test_available_filter(self):
        html = self.client.get("/catalog/?available=1").content.decode()
        self.assertNotIn("Товар 0<", html)

    def test_invalid_input_does_not_break_page(self):
        for query in ("?min_price=abc&max_price=%27", "?page=999", "?category=zzz", "?sort=DROP TABLE"):
            self.assertEqual(self.client.get("/catalog/" + query).status_code, 200, query)

    def test_search_is_escaped(self):
        html = self.client.get("/catalog/?q=<script>alert(1)</script>").content.decode()
        self.assertNotIn("<script>alert(1)</script>", html)

    def test_hidden_product_returns_404(self):
        hidden = make_product(name="Скрытый", slug="skrytyj", active=False)
        self.assertEqual(self.client.get(hidden.get_absolute_url()).status_code, 404)

    def test_category_page_has_breadcrumbs(self):
        category = Product.objects.first().category
        html = self.client.get(category.get_absolute_url()).content.decode()
        self.assertIn('class="breadcrumbs"', html)
        self.assertIn("<h1>Палатки и тенты</h1>", html)
