import pytest
import responses
from django.conf import settings
from django.contrib.auth.models import Group, User
from rest_framework.test import APIClient

from mailadmin.models import OrgUnit, Prefix
from tests.fakeldap import FakeDirectory

# DjangoPostfixDovecotAPI reads its URL when mailadmin.views is imported, so the tests
# use whatever the settings say rather than overriding it.
MXAPI = settings.DPD_API_URL
DOMAIN = "example.org"


@pytest.fixture(autouse=True)
def email_domain(settings):
    settings.NEUF_EMAIL_DOMAIN_NAME = DOMAIN
    return DOMAIN


@pytest.fixture(autouse=True)
def directory(monkeypatch):
    """pacman, as an empty in-memory directory: no test reaches a real LDAP server."""
    d = FakeDirectory()
    monkeypatch.setattr("ldap.initialize", d.initialize)
    return d


@pytest.fixture
def mxapi():
    """mxapi's HTTP API. A call the test did not register raises ConnectionError, which
    mailadmin turns into a 503."""
    with responses.RequestsMock(assert_all_requests_are_fired=False) as rsps:
        yield rsps


@pytest.fixture
def groups(db):
    return {name: Group.objects.create(name=name) for name in ["kak-styret", "edb", "tekst", "lurkers"]}


@pytest.fixture
def orgunits(groups):
    """kak (prefixes kak, bar) is administered by kak-styret, edb (prefix edb) by edb;
    gone (prefix gone) is inactive; empty has no prefixes."""
    kak = OrgUnit.objects.create(name="KAK")
    kak.admin_groups.add(groups["kak-styret"])
    kak.member_groups.add(groups["lurkers"])
    Prefix.objects.create(name="kak", orgunit=kak)
    Prefix.objects.create(name="bar", orgunit=kak)

    edb = OrgUnit.objects.create(name="EDB")
    edb.admin_groups.add(groups["edb"])
    Prefix.objects.create(name="edb", orgunit=edb)

    gone = OrgUnit.objects.create(name="Gone", is_active=False)
    gone.admin_groups.add(groups["kak-styret"])
    Prefix.objects.create(name="gone", orgunit=gone)

    empty = OrgUnit.objects.create(name="Empty")
    empty.admin_groups.add(groups["kak-styret"])
    return {"kak": kak, "edb": edb, "gone": gone, "empty": empty}


@pytest.fixture
def users(groups, orgunits):
    """kak_admin is in kak-styret, both is in kak-styret and edb, member is only in a
    member group, nobody is in no group."""
    kak_admin = User.objects.create_user("kak_admin")
    kak_admin.groups.add(groups["kak-styret"])
    both = User.objects.create_user("both")
    both.groups.add(groups["kak-styret"], groups["edb"])
    member = User.objects.create_user("member")
    member.groups.add(groups["lurkers"])
    return {
        "kak_admin": kak_admin,
        "both": both,
        "member": member,
        "nobody": User.objects.create_user("nobody"),
        "root": User.objects.create_superuser("root"),
    }


@pytest.fixture
def api_as(users):
    def client(name):
        c = APIClient()
        c.force_authenticate(users[name])
        return c

    return client
