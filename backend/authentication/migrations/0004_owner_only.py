"""Remove retired account roles without changing the Owner or clinical tables.

Back up an existing installation before applying this irreversible migration.
"""
from django.conf import settings
from django.contrib.sessions.backends.db import SessionStore
from django.db import migrations


def remove_retired_accounts(apps, schema_editor):
    alias = schema_editor.connection.alias
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
    Session = apps.get_model('sessions', 'Session')
    Group = apps.get_model('auth', 'Group')
    Registration = apps.get_model('authentication', 'OwnerRegistration')
    owners = list(User.objects.using(alias).filter(is_superuser=True))
    registered = Registration.objects.using(alias).filter(pk=1).values_list('owner_id', flat=True).first()
    if len(owners) > 1 or (registered is not None and not any(u.pk == registered for u in owners)):
        raise RuntimeError('Owner identity is inconsistent; stop and inspect before account cleanup.')
    retired_ids = {str(pk) for pk in User.objects.using(alias).filter(is_superuser=False).values_list('pk', flat=True)}
    decoder = SessionStore()
    retired_sessions = [session.pk for session in Session.objects.using(alias).all().iterator()
                        if str(decoder.decode(session.session_data).get('_auth_user_id')) in retired_ids]
    Session.objects.using(alias).filter(pk__in=retired_sessions).delete()
    # Access grants and account-local relationships cascade. Clinical rows use
    # student/medicine IDs and are deliberately outside this deletion scope.
    User.objects.using(alias).filter(is_superuser=False).delete()
    Group.objects.using(alias).filter(name__in=['CLINIC_ADMIN', 'CLINIC_STAFF']).delete()


class Migration(migrations.Migration):
    dependencies = [('authentication', '0003_accessgrant')]
    operations = [migrations.RunPython(remove_retired_accounts)]
