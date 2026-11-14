"""The read-only endpoints the frontend loads: org units, the user, and domains."""

import pytest

from tests.conftest import DOMAIN, MXAPI


def names(res):
    return sorted(ou["name"] for ou in res.json())


# --- /api/orgunits/: the org units the user administers ------------------------------


def test_orgunits_of_an_admin(api_as):
    # Not Gone (inactive) or Empty (no prefixes), though kak-styret administers both
    assert names(api_as("kak_admin").get("/api/orgunits/")) == ["KAK"]


def test_orgunits_union_without_duplicates(api_as):
    assert names(api_as("both").get("/api/orgunits/")) == ["EDB", "KAK"]


def test_orgunits_superuser_sees_every_active_one_with_prefixes(api_as):
    assert names(api_as("root").get("/api/orgunits/")) == ["EDB", "KAK"]


@pytest.mark.parametrize("user", ["member", "nobody"])
def test_orgunits_member_groups_give_nothing(api_as, user):
    assert api_as(user).get("/api/orgunits/").json() == []


def test_orgunit_fields(api_as, groups, orgunits):
    (kak,) = api_as("kak_admin").get("/api/orgunits/").json()
    assert set(kak) == {
        "id",
        "admin_groups",
        "member_groups",
        "prefixes",
        "inside_id",
        "name",
        "is_active",
        "created",
        "update",
    }
    assert kak["id"] == orgunits["kak"].pk
    assert sorted(kak["prefixes"]) == ["bar", "kak"]
    assert kak["admin_groups"] == [{"id": groups["kak-styret"].pk, "name": "kak-styret"}]
    assert kak["member_groups"] == [{"id": groups["lurkers"].pk, "name": "lurkers"}]


def test_orgunit_detail_only_for_ones_administered(api_as, orgunits):
    c = api_as("kak_admin")
    assert c.get(f"/api/orgunits/{orgunits['kak'].pk}/").status_code == 200
    assert c.get(f"/api/orgunits/{orgunits['edb'].pk}/").status_code == 404


def test_orgunits_are_read_only(api_as):
    assert api_as("root").post("/api/orgunits/", {"name": "x"}, format="json").status_code == 405


def test_orgunits_need_a_login(client, users):
    assert client.get("/api/orgunits/").status_code == 403


def test_orgunits_all_is_shadowed_by_the_detail_route(api_as):
    # api/orgunits/all is registered after api/orgunits, whose detail route takes "all"
    # as a pk first. Nothing in the frontend calls it.
    assert api_as("root").get("/api/orgunits/all/").status_code == 404


# --- /api/me/ --------------------------------------------------------------------


def test_me_lists_only_the_user(api_as, users, groups):
    res = api_as("kak_admin").get("/api/me/")
    assert res.status_code == 200
    (me,) = res.json()
    assert me["id"] == users["kak_admin"].pk
    assert me["username"] == "kak_admin"
    assert me["groups"] == [{"id": groups["kak-styret"].pk, "name": "kak-styret"}]
    assert "password" not in me
    assert "user_permissions" not in me


def test_me_detail_of_another_user_is_404(api_as, users):
    assert api_as("kak_admin").get(f"/api/me/{users['root'].pk}/").status_code == 404


# --- /api/domains/ ---------------------------------------------------------------


def test_domains_asks_mxapi_for_the_configured_domain(api_as, mxapi):
    mxapi.get(f"{MXAPI}/domains/", json=[{"id": 3, "name": DOMAIN}])
    res = api_as("kak_admin").get("/api/domains/")
    assert res.json() == [{"id": 3, "name": DOMAIN}]
    assert mxapi.calls[0].request.url.endswith(f"/domains/?name={DOMAIN}")


def test_domains_needs_no_login(client, mxapi, db):
    # get_domains has no permission class, and REST_FRAMEWORK sets no default
    mxapi.get(f"{MXAPI}/domains/", json=[{"id": 3, "name": DOMAIN}])
    assert client.get("/api/domains/").status_code == 200
