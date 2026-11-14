"""Logging in against LDAP (pacman): by username or by email address, the Django user it
creates or updates, the groups it mirrors and the flags those groups set. The directory is
tests.fakeldap's, laid out as pacman's: posixAccounts in ou=People, posixGroups in ou=Groups."""

import pytest
from django.contrib.auth import authenticate
from django.contrib.auth.models import Group, User

PEOPLE = "ou=People,dc=neuf,dc=no"
GROUPS = "ou=Groups,dc=neuf,dc=no"


@pytest.fixture(autouse=True)
def anonymous_bind(settings):
    # As in production's local_settings.py: pacman is searched without a bind DN.
    settings.AUTH_LDAP_U_BIND_DN = ""
    settings.AUTH_LDAP_U_BIND_PASSWORD = ""
    settings.AUTH_LDAP_E_BIND_DN = ""
    settings.AUTH_LDAP_E_BIND_PASSWORD = ""


@pytest.fixture
def people(directory):
    def person(uid, gid, mail, password="pw"):
        directory.add(
            f"uid={uid},{PEOPLE}",
            password=password,
            objectClass=["posixAccount", "inetOrgPerson"],
            uid=[uid],
            gidNumber=[gid],
            mail=[mail],
            givenName=[uid.title()],
            sn=["Testesen"],
            homeDirectory=[f"/home/{uid}"],
        )

    def group(cn, gid, *members):
        directory.add(
            f"cn={cn},{GROUPS}",
            objectClass=["posixGroup"],
            cn=[cn],
            gidNumber=[gid],
            memberUid=list(members),
        )

    person("kari", 5001, "kari@example.org")
    person("ola", 5002, "Ola.Nordmann@example.org")
    person("passiv", 5003, "passiv@example.org")
    person("admin", 5004, "admin@example.org")
    group("kari", 5001)  # her primary group, matched by gidNumber
    group("dns-aktiv", 6000, "kari", "ola", "admin")
    group("kak-styret", 6001, "kari")
    group("edb", 6002, "ola", "admin")
    group("edbadmin", 6003, "admin")
    return directory


def groups_of(username):
    return sorted(User.objects.get(username=username).groups.values_list("name", flat=True))


def test_login_by_username(people, db):
    user = authenticate(username="kari", password="pw")
    assert user.username == "kari"
    assert (user.first_name, user.last_name, user.email) == ("Kari", "Testesen", "kari@example.org")
    assert (user.is_active, user.is_staff, user.is_superuser) == (True, False, False)
    assert not user.has_usable_password()


def test_login_mirrors_ldap_groups_including_the_primary_one(people, db):
    authenticate(username="kari", password="pw")
    assert groups_of("kari") == ["dns-aktiv", "kak-styret", "kari"]


def test_mirroring_drops_groups_the_user_has_left(people, db):
    authenticate(username="kari", password="pw")
    kak = people.entries[f"cn=kak-styret,{GROUPS}".lower()][1]
    kak["memberUid"] = []
    authenticate(username="kari", password="pw")
    assert groups_of("kari") == ["dns-aktiv", "kari"]
    assert Group.objects.filter(name="kak-styret").exists()  # the group itself stays


def test_mirrored_group_gives_its_org_units(people, db, client):
    from mailadmin.models import OrgUnit, Prefix

    authenticate(username="kari", password="pw")  # creates the kak-styret group
    kak = OrgUnit.objects.create(name="KAK")
    kak.admin_groups.add(Group.objects.get(name="kak-styret"))
    Prefix.objects.create(name="kak", orgunit=kak)

    assert client.login(username="kari", password="pw")
    assert [ou["name"] for ou in client.get("/api/orgunits/").json()] == ["KAK"]


def test_edb_is_staff_and_edbadmin_is_superuser(people, db):
    ola = authenticate(username="ola", password="pw")
    assert (ola.is_staff, ola.is_superuser) == (True, False)
    admin = authenticate(username="admin", password="pw")
    assert (admin.is_staff, admin.is_superuser) == (True, True)


def test_flags_follow_ldap_on_every_login(people, db):
    authenticate(username="ola", password="pw")
    edb = people.entries[f"cn=edb,{GROUPS}".lower()][1]
    edb["memberUid"] = ["admin"]
    ola = authenticate(username="ola", password="pw")
    assert ola.is_staff is False


def test_not_in_dns_aktiv_cannot_log_in(people, db):
    assert authenticate(username="passiv", password="pw") is None
    assert authenticate(username="passiv@example.org", password="pw") is None
    # The user is still created, inactive, as django-auth-ldap does
    assert User.objects.get(username="passiv").is_active is False


def test_session_of_a_user_made_inactive_ends(people, client, db):
    assert client.login(username="kari", password="pw")
    assert client.get("/lists/").status_code == 200
    User.objects.filter(username="kari").update(is_active=False)
    assert client.get("/lists/").status_code == 302


def test_not_in_dns_aktiv_cannot_log_in_through_the_form(people, client, db):
    res = client.post("/", {"username": "passiv", "password": "pw"})
    assert res.status_code == 200
    assert res.context["form"].errors
    assert client.get("/lists/").status_code == 302


def test_wrong_password(people, db):
    assert authenticate(username="kari", password="wrong") is None
    assert not User.objects.filter(username="kari").exists()


def test_unknown_user(people, db):
    assert authenticate(username="nobody", password="pw") is None


def test_login_by_email_uses_the_uid_as_username(people, db):
    user = authenticate(username="Ola.Nordmann@example.org", password="pw")
    assert user.username == "ola"
    assert user.email == "Ola.Nordmann@example.org"
    assert groups_of("ola") == ["dns-aktiv", "edb"]


def test_email_and_username_login_are_the_same_user(people, db):
    by_name = authenticate(username="ola", password="pw")
    by_mail = authenticate(username="ola.nordmann@example.org", password="pw")
    assert by_name.pk == by_mail.pk
    assert User.objects.count() == 1


def test_email_login_finds_an_existing_user_case_insensitively(people, db):
    existing = User.objects.create_user("Ola")
    assert authenticate(username="ola.nordmann@example.org", password="pw").pk == existing.pk


def test_searches_bind_anonymously_then_as_the_user(people, db):
    authenticate(username="kari", password="pw")
    assert "" in people.binds
    assert f"uid=kari,{PEOPLE}".lower() in people.binds  # django-auth-ldap lowercases DNs


def test_local_password_still_works_for_a_django_only_user(people, db):
    User.objects.create_user("local", password="pw2")
    assert authenticate(username="local", password="pw2").username == "local"


# --- the login page --------------------------------------------------------------


def test_login_form_logs_in_and_goes_to_lists(people, client, db):
    res = client.post("/", {"username": "kari", "password": "pw"})
    assert res.status_code == 302
    assert res.url == "/lists/"
    assert client.get("/lists/").status_code == 200


def test_login_form_with_wrong_password_shows_the_form(people, client, db):
    res = client.post("/", {"username": "kari", "password": "wrong"})
    assert res.status_code == 200
    assert res.context["form"].errors
    assert client.get("/lists/").status_code == 302


@pytest.mark.parametrize("login", ["kari", "kari@example.org"])
def test_ldap_has_timeouts(people, db, login):
    import ldap

    authenticate(username=login, password="pw")
    assert people.options[ldap.OPT_NETWORK_TIMEOUT] == 5
    assert people.options[ldap.OPT_TIMEOUT] == 10
