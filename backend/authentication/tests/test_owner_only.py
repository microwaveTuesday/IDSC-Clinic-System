from importlib import import_module
from types import SimpleNamespace
from datetime import timedelta

import jwt

from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.tokens import default_token_generator
from django.contrib.sessions.models import Session
from django.db import connection
from django.test import Client, TestCase
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils import timezone
from django.conf import settings

from authentication.models import AccessGrant, OwnerRegistration
from authentication.jwt_auth import signing_key
from clinic.models import HealthRecord


PASSWORD = "SyntheticOwner!49183"


class OwnerOnlyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.owner = User.objects.create_superuser(username="only_owner", password=PASSWORD)
        cls.legacy = User.objects.create_user(username="retired_staff", email="legacy@example.test", password=PASSWORD)
        for name in ["CLINIC_ADMIN", "CLINIC_STAFF"]:
            cls.legacy.groups.add(Group.objects.get_or_create(name=name)[0])

    def test_only_owner_credentials_issue_jwt(self):
        for user, expected in [(self.owner, 200), (self.legacy, 401)]:
            response = self.client.post('/api/v1/auth/login/', {'username': user.username, 'password': PASSWORD}, content_type='application/json')
            self.assertEqual(response.status_code, expected)
            if expected == 200:
                self.assertEqual(response.json()['user']['role'], 'OWNER')
                self.assertIn('access_token', response.json())
                self.client.logout()
            else:
                self.assertNotIn('access_token', response.json())

    def test_legacy_session_is_rejected_even_with_retired_groups(self):
        self.client.force_login(self.legacy)
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)
        self.assertEqual(self.client.get('/api/v1/dashboard/').status_code, 401)

    def test_fresh_signed_legacy_token_cannot_claim_owner_access(self):
        self.client.force_login(self.legacy)
        now = timezone.now()
        grant = AccessGrant.objects.create(user=self.legacy,
            session_key=self.client.cookies['sessionid'].value,
            expires_at=now + timedelta(minutes=5))
        token = jwt.encode({'sub': str(self.legacy.pk), 'jti': str(grant.pk),
            'role': 'OWNER', 'iss': settings.JWT_ISSUER, 'aud': settings.JWT_AUDIENCE,
            'iat': now, 'nbf': now, 'exp': now + timedelta(minutes=5),
            'token_type': 'access'}, signing_key(), algorithm='HS256')
        # A new cookie-free client rules out session-cookie fallback.
        response = Client().get('/api/v1/dashboard/', HTTP_AUTHORIZATION='Bearer ' + token)
        self.assertEqual(response.status_code, 401)

    def test_management_and_django_admin_routes_are_removed(self):
        self.client.force_login(self.owner)
        for path in ['/api/v1/users/', '/api/v1/users/1/', '/api/v1/users/1/activate/',
                     '/api/v1/users/1/deactivate/', '/api/v1/admins/', '/api/v1/admins/1/',
                     '/api/v1/admins/1/activate/', '/api/v1/admins/1/deactivate/', '/admin/']:
            for method in ['get', 'post', 'patch', 'delete']:
                with self.subTest(path=path, method=method):
                    self.assertEqual(getattr(self.client, method)(path).status_code, 404)

    def test_reset_request_for_retired_account_returns_not_found(self):
        response = self.client.post('/api/auth/password/reset/', {'email': self.legacy.email}, content_type='application/json')
        self.assertEqual(response.status_code, 404)

    def test_preexisting_reset_token_cannot_restore_retired_account(self):
        token = default_token_generator.make_token(self.legacy)
        response = self.client.post('/api/auth/password/reset/confirm/', {
            'uid': urlsafe_base64_encode(force_bytes(self.legacy.pk)), 'token': token,
            'new_password': 'DifferentSynthetic!71923', 'confirm_password': 'DifferentSynthetic!71923',
        }, content_type='application/json')
        self.assertEqual(response.status_code, 400)
        self.legacy.refresh_from_db()
        self.assertTrue(self.legacy.check_password(PASSWORD))

    def test_cleanup_preserves_owner_credentials_session_and_medical_records(self):
        owner_browser = Client()
        owner_browser.force_login(self.owner)
        old_browser = Client()
        old_browser.force_login(self.legacy)
        owner_session = owner_browser.cookies['sessionid'].value
        old_session = old_browser.cookies['sessionid'].value
        retired_grant = AccessGrant.objects.create(user=self.legacy,
            session_key=old_session, expires_at=timezone.now() + timedelta(minutes=5))
        record = HealthRecord.objects.create(student_id='2026-0001')
        original_hash = self.owner.password
        migrate = import_module('authentication.migrations.0004_owner_only').remove_retired_accounts
        migrate(apps, SimpleNamespace(connection=connection))
        self.owner.refresh_from_db()
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertEqual(self.owner.password, original_hash)
        self.assertTrue(self.owner.is_active)
        self.assertEqual(OwnerRegistration.objects.get(pk=1).owner_id, self.owner.pk)
        self.assertTrue(Session.objects.filter(pk=owner_session).exists())
        self.assertFalse(Session.objects.filter(pk=old_session).exists())
        self.assertFalse(AccessGrant.objects.filter(pk=retired_grant.pk).exists())
        self.assertTrue(HealthRecord.objects.filter(pk=record.pk).exists())
        self.assertFalse(Group.objects.filter(name__in=['CLINIC_ADMIN', 'CLINIC_STAFF']).exists())

    def test_schema_exposes_owner_only_and_no_management_operations(self):
        response = self.client.get('/api/schema/', HTTP_ACCEPT='application/vnd.oai.openapi+json')
        schema = response.json()
        self.assertFalse(any('/admins' in p or '/users' in p for p in schema['paths']))
        enums = schema['components']['schemas']
        roles = [v['enum'] for k, v in enums.items() if k == 'RoleEnum']
        self.assertEqual(roles, [['OWNER']])
