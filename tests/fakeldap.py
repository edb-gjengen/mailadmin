"""An in-memory LDAP directory for django-auth-ldap, in place of python-ldap's connection.

It answers the calls django-auth-ldap makes: simple_bind_s, search_s with the filters
mailadmin's settings produce (=, &, |, and * as a presence test) and compare_s.
"""

import ldap


def _parse(filterstr):
    """'(&(a=b)(|(c=d)(e=*)))' -> ("&", [("=", "a", "b"), ("|", [...])])"""
    node, rest = _parse_at(filterstr.strip())
    if rest:
        raise ValueError(f"trailing input in filter {filterstr!r}")
    return node


def _parse_at(s):
    if not s.startswith("("):
        raise ValueError(f"expected ( in filter at {s!r}")
    s = s[1:]
    if s[0] in "&|":
        op, s = s[0], s[1:]
        children = []
        while s.startswith("("):
            child, s = _parse_at(s)
            children.append(child)
        return (op, children), s[1:]
    end = s.index(")")
    attr, value = s[:end].split("=", 1)
    return ("=", attr, value), s[end + 1 :]


def _unescape(value):
    # ldap.filter.escape_filter_chars writes \XX for special characters
    out, i = "", 0
    while i < len(value):
        if value[i] == "\\":
            out += chr(int(value[i + 1 : i + 3], 16))
            i += 3
        else:
            out += value[i]
            i += 1
    return out


def _matches(node, attrs):
    if node[0] == "&":
        return all(_matches(child, attrs) for child in node[1])
    if node[0] == "|":
        return any(_matches(child, attrs) for child in node[1])
    _, attr, value = node
    values = {v.lower() for v in attrs.get(attr, [])}
    if value == "*":
        return bool(values)
    return _unescape(value).lower() in values


class FakeDirectory:
    """Entries by DN, each a dict of attribute -> list of str, plus passwords by DN."""

    def __init__(self):
        self.entries = {}
        self.passwords = {}
        self.binds = []
        self.options = {}

    def add(self, dn, password=None, **attrs):
        self.entries[dn.lower()] = (dn, {k: [str(v) for v in vs] for k, vs in attrs.items()})
        if password is not None:
            self.passwords[dn.lower()] = password

    def initialize(self, uri, **kwargs):  # noqa: ARG002
        return FakeConnection(self)


class FakeConnection:
    def __init__(self, directory):
        self.directory = directory

    def set_option(self, option, value):
        self.directory.options[option] = value

    def simple_bind_s(self, who="", cred=""):
        self.directory.binds.append(who)
        expected = self.directory.passwords.get(who.lower())
        if expected is not None and cred != expected:
            raise ldap.INVALID_CREDENTIALS({"desc": "Invalid credentials"})

    def search_s(self, base, scope, filterstr="(objectClass=*)", attrlist=None):  # noqa: ARG002
        node = _parse(filterstr)
        base = base.lower()
        results = []
        for key, (dn, attrs) in sorted(self.directory.entries.items()):
            parent = key.split(",", 1)[1] if "," in key else ""
            if scope == ldap.SCOPE_ONELEVEL and parent != base:
                continue
            if scope == ldap.SCOPE_BASE and key != base:
                continue
            if scope == ldap.SCOPE_SUBTREE and not (key == base or key.endswith("," + base)):
                continue
            if _matches(node, attrs):
                results.append((dn, {k: [v.encode() for v in vs] for k, vs in attrs.items()}))
        return results

    def compare_s(self, dn, attr, value):
        entry = self.directory.entries.get(dn.lower())
        if entry is None:
            raise ldap.NO_SUCH_OBJECT({"desc": "No such object"})
        value = value.decode() if isinstance(value, bytes) else value
        return value in entry[1].get(attr, [])

    def unbind_s(self):
        pass
