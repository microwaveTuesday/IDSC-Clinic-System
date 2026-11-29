from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase, APIClient


class OwnerPermissionContractTests(APITestCase):
    paths = ["/api/auth/me/", "/api/v1/dashboard/", "/api/v1/students/",
             "/api/v1/health-records/", "/api/v1/consultations/", "/api/v1/health-statuses/",
             "/api/v1/medicines/", "/api/v1/medicine-dispensations/",
             "/api/v1/reports/medicine-inventory/",
             "/api/v1/integrations/faculty/health-status/2026-0001/",
             "/api/v1/integrations/student-portal/health-status/2026-0001/"]

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.owner = User.objects.create_superuser(username="permission_owner", password="SyntheticOwner!49183")
        cls.legacy = User.objects.create_user(username="retired_account", password="SyntheticOld!49183")
        for name in ["CLINIC_ADMIN", "CLINIC_STAFF"]:
            cls.legacy.groups.add(Group.objects.get_or_create(name=name)[0])

    def test_health_remains_public(self):
        self.assertEqual(self.client.get("/health").status_code, 200)

    def test_anonymous_protected_requests_are_401_problem_json(self):
        for path in self.paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 401)
                self.assertTrue(response["Content-Type"].startswith("application/problem+json"))
                self.assertEqual(response.json()["status"], 401)

    def test_retired_groups_never_grant_access(self):
        self.client.force_authenticate(self.legacy)
        for path in self.paths:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 403)

    def test_owner_can_use_clinic_and_integration_endpoints(self):
        self.client.force_authenticate(self.owner)
        for path in self.paths:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)
