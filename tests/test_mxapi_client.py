"""DjangoPostfixDovecotAPI, mailadmin's client for mxapi: the requests it makes and how it
turns mxapi's answers and failures into responses. mxapi's tests/test_mailadmin_contract.py
checks the other side of the same calls."""

import json
from urllib.parse import parse_qs, urlparse

import pytest
import requests

from mailadmin.api import DjangoPostfixDovecotAPI, DPDAPIException

URL = "http://mxapi.test/api"


@pytest.fixture
def client():
    return DjangoPostfixDovecotAPI(base_url=URL, username="mailadminuser", password="secret")


def query(call):
    return parse_qs(urlparse(call.request.url).query)


def test_list_aliases_regex(client, mxapi):
    mxapi.get(f"{URL}/aliases/", json=[{"id": 1}])
    assert client.list_aliases_regex("^kak-|^kak@") == [{"id": 1}]
    (call,) = mxapi.calls
    assert query(call) == {"domain__name": ["example.org"], "source__iregex": ["^kak-|^kak@"]}
    # requests' HTTPBasicAuth for mailadminuser:secret
    assert call.request.headers["Authorization"] == "Basic bWFpbGFkbWludXNlcjpzZWNyZXQ="


def test_list_domains_by_name(client, mxapi):
    mxapi.get(f"{URL}/domains/", json=[{"id": 3, "name": "example.org"}])
    assert client.list_domains(name="example.org") == [{"id": 3, "name": "example.org"}]
    assert query(mxapi.calls[0]) == {"name": ["example.org"]}


def test_list_domains_unfiltered(client, mxapi):
    mxapi.get(f"{URL}/domains/", json=[])
    client.list_domains()
    assert query(mxapi.calls[0]) == {}


def test_create_aliases(client, mxapi):
    mxapi.post(f"{URL}/aliases/create_bulk/", json=[{"id": 9}], status=201)
    data = [{"source": "kak-a@example.org", "destination": "b@c.no", "domain": 3}]
    assert client.create_aliases(data) == [{"id": 9}]
    assert json.loads(mxapi.calls[0].request.body) == data
    assert "X-Acting-User" not in mxapi.calls[0].request.headers


def test_writes_name_the_acting_user(client, mxapi):
    mxapi.post(f"{URL}/aliases/create_bulk/", json=[], status=201)
    mxapi.delete(f"{URL}/aliases/delete_bulk/", status=204)
    client.create_aliases([], actor="ola")
    client.delete_aliases([], actor="ola")
    assert [c.request.headers["X-Acting-User"] for c in mxapi.calls] == ["ola", "ola"]


def test_delete_aliases_with_empty_answer_returns_none(client, mxapi):
    mxapi.delete(f"{URL}/aliases/delete_bulk/", status=204)
    data = [{"source": "kak-a@example.org", "destination": "b@c.no", "domain": 3}]
    assert client.delete_aliases(data) is None
    assert json.loads(mxapi.calls[0].request.body) == data


def test_mxapi_unreachable_is_503(client, mxapi):
    mxapi.get(f"{URL}/domains/", body=requests.exceptions.ConnectionError("refused"))
    with pytest.raises(DPDAPIException) as e:
        client.list_domains()
    assert e.value.status_code == 503
    assert e.value.detail["error"].startswith(f"mxapi at {URL}/domains/ unavailable")


def test_requests_have_a_timeout(client, mxapi):
    mxapi.get(f"{URL}/domains/", json=[])
    client.list_domains()
    assert mxapi.calls[0].request.req_kwargs["timeout"] == (5, 30)


def test_mxapi_timeout_is_503(client, mxapi):
    mxapi.get(f"{URL}/domains/", body=requests.exceptions.ReadTimeout("slow"))
    with pytest.raises(DPDAPIException) as e:
        client.list_domains()
    assert e.value.status_code == 503


def test_mxapi_json_error_keeps_status_and_body(client, mxapi):
    mxapi.post(f"{URL}/aliases/create_bulk/", json={"source": ["bad"]}, status=400)
    with pytest.raises(DPDAPIException) as e:
        client.create_aliases([])
    assert (e.value.status_code, e.value.detail) == (400, {"source": ["bad"]})


def test_mxapi_non_json_error(client, mxapi):
    mxapi.get(f"{URL}/aliases/", body="<html>Bad Gateway</html>", status=502)
    with pytest.raises(DPDAPIException) as e:
        client.list_aliases_regex("x")
    assert (e.value.status_code, e.value.detail) == (502, "mxapi fatal error")


def test_mxapi_unauthorized(client, mxapi):
    mxapi.get(f"{URL}/domains/", json={"detail": "Unauthorized"}, status=401)
    with pytest.raises(DPDAPIException) as e:
        client.list_domains()
    assert e.value.status_code == 401


def test_unreachable_mxapi_through_the_view_is_503(api_as, mxapi):
    from tests.conftest import MXAPI

    mxapi.get(f"{MXAPI}/aliases/", body=requests.exceptions.ConnectionError("refused"))
    res = api_as("kak_admin").get("/api/aliases/")
    assert res.status_code == 503
    assert "unavailable" in res.json()["error"]


def test_a_name_mxapi_would_refuse_is_left_out(client, mxapi):
    mxapi.post(f"{URL}/aliases/create_bulk/", json=[], status=201)
    client.create_aliases([], actor="jørn")
    assert "X-Acting-User" not in mxapi.calls[0].request.headers
