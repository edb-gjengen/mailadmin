"""The server-rendered pages: login, the lists page that loads the frontend, logout, and
the admin where org units and prefixes are kept."""

import pytest

from mailadmin.models import OrgUnit, Prefix


def test_index_shows_the_login_form(client, db):
    res = client.get("/")
    assert res.status_code == 200
    assert b'name="username"' in res.content
    assert b'name="password"' in res.content
    assert b"galtinn.neuf.no/auth/password_reset" in res.content


def test_index_sends_a_logged_in_user_to_lists(client, users):
    client.force_login(users["kak_admin"])
    res = client.get("/")
    assert (res.status_code, res.url) == (302, "/lists/")


def test_lists_loads_the_frontend(client, users):
    client.force_login(users["kak_admin"])
    res = client.get("/lists/")
    assert res.status_code == 200
    assert b'id="app"' in res.content
    assert b"mailadmin/dist/main.js" in res.content
    assert b"mailadmin/dist/main.css" in res.content
    assert "csrftoken" in res.cookies  # the frontend sends it back as x-csrftoken


def test_lists_needs_a_login(client, db):
    res = client.get("/lists/")
    assert (res.status_code, res.url) == (302, "/accounts/login/?next=/lists/")


def test_accounts_login_page(client, db):
    res = client.get("/accounts/login/?next=/lists/")
    assert res.status_code == 200
    assert b'name="username"' in res.content


def test_accounts_login_goes_to_next(client, db):
    from django.contrib.auth.models import User

    User.objects.create_user("local", password="pw")
    res = client.post("/accounts/login/?next=/lists/", {"username": "local", "password": "pw"})
    assert (res.status_code, res.url) == (302, "/lists/")


def test_logout(client, users):
    client.force_login(users["kak_admin"])
    res = client.get("/accounts/logout/")
    assert (res.status_code, res.url) == (302, "/")
    assert client.get("/lists/").status_code == 302


# --- admin -----------------------------------------------------------------------


@pytest.fixture
def admin_client(client, users):
    client.force_login(users["root"])
    return client


@pytest.mark.parametrize(
    "path",
    [
        "/admin/",
        "/admin/mailadmin/orgunit/",
        "/admin/mailadmin/orgunit/?is_active__exact=0",
        "/admin/mailadmin/orgunit/add/",
        "/admin/mailadmin/prefix/",
        "/admin/auth/group/",
        "/admin/auth/user/",
    ],
)
def test_admin_pages(admin_client, path):
    assert admin_client.get(path).status_code == 200


def test_admin_orgunit_change_page_shows_its_prefixes(admin_client, orgunits):
    res = admin_client.get(f"/admin/mailadmin/orgunit/{orgunits['kak'].pk}/change/")
    assert res.status_code == 200
    assert b'value="kak"' in res.content
    assert b'value="bar"' in res.content


def test_admin_adds_an_orgunit_with_a_prefix(admin_client, groups):
    res = admin_client.post(
        "/admin/mailadmin/orgunit/add/",
        {
            "name": "Studentradio",
            "is_active": "on",
            "admin_groups": [groups["tekst"].pk],
            "member_groups": [],
            "inside_id": "",
            "prefixes-TOTAL_FORMS": "1",
            "prefixes-INITIAL_FORMS": "0",
            "prefixes-MIN_NUM_FORMS": "0",
            "prefixes-MAX_NUM_FORMS": "1000",
            "prefixes-0-name": "radio",
        },
    )
    assert res.status_code == 302
    ou = OrgUnit.objects.get(name="Studentradio")
    assert list(ou.admin_groups.all()) == [groups["tekst"]]
    assert list(Prefix.objects.filter(orgunit=ou).values_list("name", flat=True)) == ["radio"]


def test_admin_needs_staff(client, users):
    client.force_login(users["kak_admin"])
    res = client.get("/admin/mailadmin/orgunit/")
    assert res.status_code == 302
    assert res.url.startswith("/admin/login/")
