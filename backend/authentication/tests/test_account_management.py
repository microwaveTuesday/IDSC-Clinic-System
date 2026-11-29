from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase

User = get_user_model()
PASSWORD = "ClinicAccount!83047"
NEW_PASSWORD = "DifferentAdmin!28496"
USERNAME_URL = "/api/auth/username/change/"
ADMINS_URL = "/api/v1/admins/"


class AccountManagementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(username="account_owner", password=PASSWORD)
        cls.staff = User.objects.create_user(username="legacy_nonowner", password=PASSWORD)
        cls.superuser = cls.admin

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.admin)
        self.token = self.client.get("/api/auth/csrf/").json()["csrfToken"]

    def post(self, url, payload):
        return self.client.post(url, payload, content_type="application/json", HTTP_X_CSRFTOKEN=self.token)

    def rename(self, **overrides):
        payload = {"new_username": "renamed_admin", "current_password": PASSWORD}
        payload.update(overrides)
        return self.post(USERNAME_URL, payload)


    def test_owner_can_rename_self_and_session_survives(self):
        response = self.rename(user_id=self.staff.pk)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "renamed_admin")
        self.assertNotIn("password", response.json())
        self.assertEqual(self.client.get("/api/auth/me/").json()["username"], "renamed_admin")
        self.staff.refresh_from_db()
        self.assertEqual(self.staff.username, "legacy_nonowner")
        self.assertFalse(Client().login(username="account_owner", password=PASSWORD))
        self.assertTrue(Client().login(username="renamed_admin", password=PASSWORD))


    def test_wrong_password_prevents_rename(self):
        response = self.rename(current_password="Incorrect!123")
        self.assertEqual(response.status_code, 400)
        self.assertIn("current_password", response.json()["errors"])
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.username, "account_owner")

    def test_duplicate_usernames_are_rejected_case_insensitively(self):
        for name in ["legacy_nonowner", "LEGACY_NONOWNER"]:
            self.assertEqual(self.rename(new_username=name).status_code, 400)

    def test_invalid_blank_long_and_unchanged_usernames_are_rejected(self):
        for name in ["", "   ", "invalid name!", "X" * 151, "account_owner"]:
            with self.subTest(name=name):
                self.assertEqual(self.rename(new_username=name).status_code, 400)

    def test_username_is_trimmed_and_unicode_normalized(self):
        response = self.rename(new_username="  Ａlpha_admin  ")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "Alpha_admin")

    def test_rename_requires_authentication_and_csrf(self):
        self.assertEqual(Client().post(USERNAME_URL, {}, content_type="application/json").status_code, 401)
        self.assertEqual(self.client.post(USERNAME_URL, {"current_password": PASSWORD, "new_username": "changed"}, content_type="application/json").status_code, 403)

    def test_rename_requires_both_fields_and_post(self):
        self.assertEqual(self.post(USERNAME_URL, {}).status_code, 400)
        self.assertEqual(self.client.get(USERNAME_URL).status_code, 405)
