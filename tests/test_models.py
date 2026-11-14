from mailadmin.models import OrgUnit, Prefix


def test_as_regex_anchors_each_prefix_before_a_dash_or_at(db):
    ou = OrgUnit.objects.create(name="KAK")
    Prefix.objects.create(name="kak", orgunit=ou)
    Prefix.objects.create(name="bar", orgunit=ou)
    assert Prefix.objects.order_by("pk").as_regex() == "^kak-|^kak@|^bar-|^bar@"


def test_as_regex_of_nothing_is_empty(db):
    assert Prefix.objects.none().as_regex() == ""


def test_as_regex_does_not_escape(db):
    # A prefix is used as a regular expression as it stands: "k.k" also matches "kak".
    Prefix.objects.create(name="k.k", orgunit=OrgUnit.objects.create(name="X"))
    assert Prefix.objects.as_regex() == "^k.k-|^k.k@"


def test_str(db):
    ou = OrgUnit.objects.create(name="KAK")
    assert str(ou) == "KAK"
    assert str(Prefix(name="kak", orgunit=ou)) == "kak"
    assert str(Prefix(name=None, orgunit=ou)) == ""


def test_orgunits_are_ordered_by_name(db):
    for name in ["b", "a", "c"]:
        OrgUnit.objects.create(name=name)
    assert list(OrgUnit.objects.values_list("name", flat=True)) == ["a", "b", "c"]
