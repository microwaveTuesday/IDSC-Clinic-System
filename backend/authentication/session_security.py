"""Revoke login sessions without modifying account identity or clinic data."""
from django.contrib.sessions.models import Session
from django.utils import timezone


def revoke_sessions(user_id):
    # The verified framework runtime uses Django's database session backend.
    keys = [session.session_key for session in Session.objects.filter(expire_date__gt=timezone.now()).iterator()
            if str(session.get_decoded().get("_auth_user_id")) == str(user_id)]
    Session.objects.filter(session_key__in=keys).delete()


