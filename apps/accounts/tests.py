from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings


class RegisterTests(TestCase):
    data = {"username": "anna", "first_name": "Анна", "email": "anna@example.com",
            "password1": "StrongPass12345!", "password2": "StrongPass12345!", "agree": "on"}

    def test_registration_requires_consent(self):
        data = {k: v for k, v in self.data.items() if k != "agree"}
        response = self.client.post("/register/", data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="anna").exists())

    def test_registration_success_logs_user_in_and_hashes_password(self):
        response = self.client.post("/register/", self.data)
        self.assertRedirects(response, "/")
        user = User.objects.get(username="anna")
        self.assertNotEqual(user.password, "StrongPass12345!")
        self.assertTrue(user.password.startswith("pbkdf2_"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_email_must_be_unique(self):
        User.objects.create_user("old", email="ANNA@example.com", password="x" * 12)
        response = self.client.post("/register/", self.data)
        self.assertFalse(User.objects.filter(username="anna").exists())
        self.assertContains(response, "уже зарегистрирован")

    def test_weak_password_is_rejected(self):
        data = dict(self.data, password1="12345678", password2="12345678")
        self.client.post("/register/", data)
        self.assertFalse(User.objects.filter(username="anna").exists())


@override_settings(LOGIN_MAX_ATTEMPTS=3)
class LoginThrottleTests(TestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user("boris", password="StrongPass12345!")

    def test_account_is_locked_after_repeated_failures(self):
        for _ in range(3):
            response = self.client.post("/login/", {"username": "boris", "password": "wrong"})
            self.assertEqual(response.status_code, 200)
        # даже верный пароль после серии ошибок не принимается
        response = self.client.post("/login/", {"username": "boris", "password": "StrongPass12345!"})
        self.assertEqual(response.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_successful_login_resets_counter(self):
        for _ in range(2):
            self.client.post("/login/", {"username": "boris", "password": "wrong"})
        response = self.client.post("/login/", {"username": "boris", "password": "StrongPass12345!"})
        self.assertEqual(response.status_code, 302)
        self.client.logout()
        for _ in range(2):
            self.client.post("/login/", {"username": "boris", "password": "wrong"})
        response = self.client.post("/login/", {"username": "boris", "password": "StrongPass12345!"})
        self.assertEqual(response.status_code, 302)

    def test_lock_does_not_affect_other_users(self):
        User.objects.create_user("vera", password="StrongPass12345!")
        for _ in range(3):
            self.client.post("/login/", {"username": "boris", "password": "wrong"})
        response = self.client.post("/login/", {"username": "vera", "password": "StrongPass12345!"})
        self.assertEqual(response.status_code, 302)

    def test_login_redirect_to_foreign_site_is_ignored(self):
        response = self.client.post("/login/?next=https://evil.example/",
                                    {"username": "boris", "password": "StrongPass12345!", "next": "https://evil.example/"})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(response.url.startswith("https://evil.example"))
