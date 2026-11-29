"""Create synthetic credentials ONLY in an explicitly disposable database."""

import os
import sys
from pathlib import Path

if os.environ.get("CLINIC_DISPOSABLE") != "1":
    raise SystemExit("Set CLINIC_DISPOSABLE=1 for a disposable validation database.")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django

django.setup()
from django.contrib.auth import get_user_model
from authentication.models import OwnerRegistration

User = get_user_model()
owner = User.objects.create_superuser(
    username=os.environ["CLINIC_TEST_USERNAME"],
    password=os.environ["CLINIC_TEST_PASSWORD"],
    email="owner@example.test",
)
OwnerRegistration.objects.update_or_create(pk=1, defaults={"owner": owner})
print("Disposable Owner provisioned; credentials omitted.")
