from django.db import migrations


def remove_email_named_users(apps, schema_editor):
    """Before LDAPEmailBackend named users by their uid, a login by email address created a
    second user named by the address. Those users hold only the groups and flags LDAP gives
    on every login, so the uid's user loses nothing. Only users LDAP created, which have no
    usable password, are removed."""
    User = apps.get_model("auth", "User")
    # The database being migrated, which need not be the default one
    db = schema_editor.connection.alias
    # An unusable password starts with "!" (django.contrib.auth.hashers)
    User.objects.using(db).filter(username__contains="@", password__startswith="!").delete()  # noqa: S106


class Migration(migrations.Migration):
    dependencies = [
        ("mailadmin", "0006_auto_20160110_1613"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.RunPython(remove_email_named_users, migrations.RunPython.noop),
    ]
