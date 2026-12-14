"""/api/aliases/ and /api/aliases/delete/: which prefixes a user may see and change, and
the calls that reach mxapi."""

import json
from urllib.parse import parse_qs, urlparse

import pytest
import responses

from tests.conftest import DOMAIN, MXAPI


def alias(source, destination="someone@gmail.com", domain=1):
    return {"source": source, "destination": destination, "domain": domain}


def sent_regex(mxapi):
    """The source__iregex of the one aliases call mxapi got, as a set of alternatives."""
    (call,) = mxapi.calls
    query = parse_qs(urlparse(call.request.url).query)
    assert query["domain__name"] == [DOMAIN]
    return set(query["source__iregex"][0].split("|"))


# --- listing --------------------------------------------------------------------


def test_list_sends_the_admins_prefixes(api_as, mxapi):
    mxapi.get(f"{MXAPI}/aliases/", json=[{"id": 1, "source": "kak-styret@example.org", "destination": "a@b.no"}])
    res = api_as("kak_admin").get("/api/aliases/")
    assert res.status_code == 200
    assert res.json() == [{"id": 1, "source": "kak-styret@example.org", "destination": "a@b.no"}]
    # Not gone's prefix: that org unit is inactive
    assert sent_regex(mxapi) == {"^kak-", "^kak@", "^bar-", "^bar@"}


def test_list_unions_every_admin_group(api_as, mxapi):
    mxapi.get(f"{MXAPI}/aliases/", json=[])
    api_as("both").get("/api/aliases/")
    assert sent_regex(mxapi) == {"^kak-", "^kak@", "^bar-", "^bar@", "^edb-", "^edb@"}


def test_list_groups_parameter_narrows_to_those_groups(api_as, mxapi, groups):
    mxapi.get(f"{MXAPI}/aliases/", json=[])
    api_as("both").get("/api/aliases/", {"groups": str(groups["edb"].pk)})
    assert sent_regex(mxapi) == {"^edb-", "^edb@"}


def test_list_groups_parameter_takes_a_comma_list(api_as, mxapi, groups):
    mxapi.get(f"{MXAPI}/aliases/", json=[])
    api_as("both").get("/api/aliases/", {"groups": f"{groups['edb'].pk},{groups['kak-styret'].pk}"})
    assert sent_regex(mxapi) == {"^kak-", "^kak@", "^bar-", "^bar@", "^edb-", "^edb@"}


def test_list_groups_parameter_ignores_groups_the_user_is_not_in(api_as, mxapi, groups):
    res = api_as("kak_admin").get("/api/aliases/", {"groups": str(groups["edb"].pk)})
    assert res.json() == {"result": "No results"}
    assert len(mxapi.calls) == 0


def test_list_superuser_gets_every_active_prefix(api_as, mxapi):
    mxapi.get(f"{MXAPI}/aliases/", json=[])
    api_as("root").get("/api/aliases/")
    assert sent_regex(mxapi) == {"^kak-", "^kak@", "^bar-", "^bar@", "^edb-", "^edb@"}


@pytest.mark.parametrize("user", ["member", "nobody"])
def test_list_without_admin_group_asks_mxapi_nothing(api_as, mxapi, user):
    res = api_as(user).get("/api/aliases/")
    assert res.status_code == 200
    assert res.json() == {"result": "No results"}
    assert len(mxapi.calls) == 0


def test_list_needs_a_login(client, mxapi, users):
    assert client.get("/api/aliases/").status_code == 403
    assert len(mxapi.calls) == 0


# --- creating -------------------------------------------------------------------


def test_create_forwards_the_aliases(api_as, mxapi):
    created = [{"id": 7, "source": "kak-ny@example.org", "destination": "someone@gmail.com", "domain": 1}]
    mxapi.post(f"{MXAPI}/aliases/create_bulk/", json=created, status=201)
    data = [alias("kak-ny@example.org"), alias("bar@example.org", "other@gmail.com")]
    res = api_as("kak_admin").post("/api/aliases/", data, format="json")
    assert res.status_code == 200
    assert res.json() == created
    (call,) = mxapi.calls
    assert json.loads(call.request.body) == data
    assert call.request.headers["X-Acting-User"] == "kak_admin"


@pytest.mark.parametrize(
    "source",
    [
        "edb-list@example.org",  # another org unit's prefix
        "gone-list@example.org",  # an inactive org unit's prefix
        "kakao@example.org",  # starts with a prefix, but not followed by - or @
        "xkak-list@example.org",  # the prefix must start the address
    ],
)
def test_create_refuses_a_source_outside_the_users_prefixes(api_as, mxapi, source):
    res = api_as("kak_admin").post("/api/aliases/", [alias(source)], format="json")
    assert res.status_code == 403
    assert len(mxapi.calls) == 0


def test_create_refuses_the_whole_batch_for_one_foreign_source(api_as, mxapi):
    data = [alias("kak-ok@example.org"), alias("edb-not@example.org")]
    res = api_as("kak_admin").post("/api/aliases/", data, format="json")
    assert res.status_code == 403
    assert len(mxapi.calls) == 0


def test_create_prefix_match_ignores_case_as_mxapi_does(api_as, mxapi):
    # mxapi lists with source__iregex and stores addresses lowercased
    mxapi.post(f"{MXAPI}/aliases/create_bulk/", json=[], status=201)
    res = api_as("kak_admin").post("/api/aliases/", [alias("KAK-list@example.org")], format="json")
    assert res.status_code == 200


def test_an_empty_prefix_gives_no_addresses(mxapi, orgunits, groups):
    # Its expression would be empty, and an empty expression matches every address
    from django.contrib.auth.models import User
    from rest_framework.test import APIClient

    from mailadmin.models import Prefix

    orgunits["empty"].admin_groups.set([groups["tekst"]])
    Prefix.objects.create(name="", orgunit=orgunits["empty"])
    user = User.objects.create_user("tekst_user")
    user.groups.add(groups["tekst"])
    c = APIClient()
    c.force_authenticate(user)

    assert c.get("/api/aliases/").json() == {"result": "No results"}
    assert c.post("/api/aliases/", [alias("anything@example.org")], format="json").status_code == 403
    assert c.post("/api/aliases/delete/", [alias("anything@example.org")], format="json").status_code == 403
    assert len(mxapi.calls) == 0


def test_create_superuser_may_use_any_source_in_the_domain(api_as, mxapi):
    mxapi.post(f"{MXAPI}/aliases/create_bulk/", json=[], status=201)
    res = api_as("root").post("/api/aliases/", [alias("anything@example.org")], format="json")
    assert res.status_code == 200


@pytest.mark.parametrize("user", ["member", "nobody"])
def test_create_without_prefixes_is_refused(api_as, mxapi, user):
    res = api_as(user).post("/api/aliases/", [alias("kak-list@example.org")], format="json")
    assert res.status_code == 403
    assert len(mxapi.calls) == 0


def test_create_refuses_a_source_outside_the_domain(api_as, mxapi):
    res = api_as("root").post("/api/aliases/", [alias("kak-list@elsewhere.org")], format="json")
    assert res.status_code == 400
    # DRF keys a list's errors by index; the frontend shows its own message either way
    assert res.json() == {"0": {"source": ["source 'kak-list@elsewhere.org' is not in domain example.org"]}}
    assert len(mxapi.calls) == 0


@pytest.mark.parametrize(
    "data",
    [
        [{"source": "kak-list@example.org", "destination": "not-an-address", "domain": 1}],
        [{"source": "kak-list@example.org", "destination": "a@b.no"}],
        [{"source": "not-an-address", "destination": "a@b.no", "domain": 1}],
        {"source": "kak-list@example.org", "destination": "a@b.no", "domain": 1},  # not a list
    ],
)
def test_create_rejects_bad_data(api_as, mxapi, data):
    res = api_as("kak_admin").post("/api/aliases/", data, format="json")
    assert res.status_code == 400
    assert len(mxapi.calls) == 0


def test_create_passes_mxapis_error_through(api_as, mxapi):
    mxapi.post(f"{MXAPI}/aliases/create_bulk/", json={"detail": "duplicate"}, status=409)
    res = api_as("kak_admin").post("/api/aliases/", [alias("kak-list@example.org")], format="json")
    assert res.status_code == 409
    assert res.json() == {"detail": "duplicate"}


# --- deleting -------------------------------------------------------------------


def test_delete_forwards_the_aliases(api_as, mxapi):
    mxapi.delete(f"{MXAPI}/aliases/delete_bulk/", status=204)
    data = [alias("bar-old@example.org")]
    res = api_as("kak_admin").post("/api/aliases/delete/", data, format="json")
    assert res.status_code == 200
    assert res.data is None  # mxapi's empty 204 becomes None
    (call,) = mxapi.calls
    assert call.request.method == "DELETE"
    assert json.loads(call.request.body) == data
    assert call.request.headers["X-Acting-User"] == "kak_admin"


def test_delete_passes_mxapis_partial_result_through(api_as, mxapi):
    mxapi.delete(f"{MXAPI}/aliases/delete_bulk/", json={"result": "not found: x"}, status=200)
    res = api_as("kak_admin").post("/api/aliases/delete/", [alias("kak-x@example.org")], format="json")
    assert res.json() == {"result": "not found: x"}


def test_delete_refuses_a_foreign_source(api_as, mxapi):
    res = api_as("kak_admin").post("/api/aliases/delete/", [alias("edb-list@example.org")], format="json")
    assert res.status_code == 403
    assert len(mxapi.calls) == 0


def test_delete_rejects_bad_data(api_as, mxapi):
    res = api_as("kak_admin").post("/api/aliases/delete/", [{"source": "kak-x@example.org"}], format="json")
    assert res.status_code == 400
    assert len(mxapi.calls) == 0


def test_delete_has_no_get(api_as):
    assert api_as("kak_admin").get("/api/aliases/delete/").status_code == 405


# --- the session the frontend uses -----------------------------------------------


@pytest.fixture
def session(users):
    from django.test import Client

    c = Client(enforce_csrf_checks=True)
    c.force_login(users["kak_admin"])
    c.get("/lists/")  # sets the csrftoken cookie, as the page does for the frontend
    return c


def test_post_without_csrf_token_is_refused(session, mxapi):
    res = session.post("/api/aliases/", [alias("kak-x@example.org")], content_type="application/json")
    assert res.status_code == 403
    assert "CSRF" in res.json()["detail"]
    assert len(mxapi.calls) == 0


def test_post_with_the_csrf_header_the_frontend_sends(session, mxapi):
    mxapi.post(f"{MXAPI}/aliases/create_bulk/", json=[], status=201)
    token = session.cookies["csrftoken"].value
    res = session.post(
        "/api/aliases/",
        [alias("kak-x@example.org")],
        content_type="application/json",
        headers={"x-csrftoken": token},
    )
    assert res.status_code == 200


@responses.activate
def test_basic_auth_and_content_type_reach_mxapi(api_as, settings):
    responses.get(f"{MXAPI}/aliases/", json=[])
    api_as("kak_admin").get("/api/aliases/")
    (call,) = responses.calls
    assert call.request.headers["Authorization"].startswith("Basic ")
    assert call.request.headers["content-type"] == "application/json"
