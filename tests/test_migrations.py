import pytest
from django.contrib.auth.hashers import make_password
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

BEFORE = [("mailadmin", "0006_auto_20160110_1613")]
AFTER = [("mailadmin", "0007_remove_email_named_users")]


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(targets)
    return executor.loader.project_state(targets).apps


@pytest.mark.django_db(transaction=True)
def test_removes_only_the_users_ldap_created_under_an_address():
    apps = migrate(BEFORE)
    User = apps.get_model("auth", "User")
    Group = apps.get_model("auth", "Group")
    group = Group.objects.create(name="kak-styret")
    ldap_unusable = make_password(None)  # what django-auth-ldap sets
    by_mail = User.objects.create(username="ola.nordmann@example.org", password=ldap_unusable)
    by_mail.groups.add(group)
    User.objects.create(username="ola", password=ldap_unusable)
    User.objects.create(username="local@example.org", password=make_password("pw"))

    apps = migrate(AFTER)
    User = apps.get_model("auth", "User")
    assert sorted(User.objects.values_list("username", flat=True)) == ["local@example.org", "ola"]
    assert apps.get_model("auth", "Group").objects.filter(name="kak-styret").exists()


def test_models_match_the_migrations(db):
    from io import StringIO

    from django.core.management import call_command

    out = StringIO()
    call_command("makemigrations", "--check", "--dry-run", stdout=out)
