from django.contrib.auth.models import User
from django.test import TestCase

from apps.core.tests import make_product
from .models import Favorite


class FavoriteRedirectTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("u", password="StrongPass12345!")
        self.product = make_product()
        self.client.force_login(self.user)
        self.url = f"/favorites/toggle/{self.product.pk}/"

    def test_foreign_referer_is_ignored(self):
        response = self.client.post(self.url, HTTP_REFERER="https://evil.example/phishing")
        self.assertRedirects(response, "/catalog/", fetch_redirect_response=False)

    def test_own_referer_is_used(self):
        response = self.client.post(self.url, HTTP_REFERER="http://testserver/catalog/?page=2")
        self.assertEqual(response.url, "http://testserver/catalog/?page=2")

    def test_toggle_adds_and_removes(self):
        self.client.post(self.url)
        self.assertTrue(Favorite.objects.filter(user=self.user, product=self.product).exists())
        self.client.post(self.url)
        self.assertFalse(Favorite.objects.filter(user=self.user, product=self.product).exists())

    def test_get_request_does_not_change_data(self):
        self.client.get(self.url)
        self.assertFalse(Favorite.objects.exists())

    def test_guest_is_sent_to_login(self):
        self.client.logout()
        self.assertEqual(self.client.post(self.url).status_code, 302)
        self.assertFalse(Favorite.objects.exists())
