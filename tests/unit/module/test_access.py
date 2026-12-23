#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""Who may sign in: the user list, the group members and the access clause, on OpenLDAP and AD."""

import ldap3
import pytest

from conftest import BASE, BIND_DN, BIND_PASSWORD

SCHEMAS = ["rfc2307", "ad"]
LOGIN_ATTR = {"rfc2307": "uid", "ad": "sAMAccountName"}


def domain(schema, port="389"):
    return {"schema": schema, "base_dn": BASE, "host": "10.0.0.1", "port": port,
            "bind_dn": BIND_DN, "bind_password": BIND_PASSWORD}


class FakeLdapproxy:
    """Builds the clause of hidden users as the core does."""

    def __init__(self, schema, hidden):
        self.schema = schema
        self.hidden = hidden

    def get_ldap_users_search_filter_clause(self, domain_name):
        if not self.hidden:
            return ""
        attr = LOGIN_ATTR[self.schema]
        return "(!(|" + "".join(f"({attr}={user})" for user in self.hidden) + "))"


@pytest.fixture
def hide(fa, monkeypatch):
    """Call hide(schema, ["user"]) to make the core hide these users."""
    def apply(schema, hidden):
        monkeypatch.setattr(fa, "Ldapproxy", lambda: FakeLdapproxy(schema, hidden))
    return apply


@pytest.fixture(params=SCHEMAS)
def schema(request):
    return request.param


def test_user_classes(fa):
    assert fa.user_classes({"schema": "rfc2307"}) == ("(objectClass=posixAccount)", "uid")
    assert fa.user_classes({"schema": "ad"}) == (
        "(&(objectClass=user)(objectCategory=person))", "sAMAccountName")


# domain_users


def test_domain_users_sorted(fa, hide, make_directory, schema):
    hide(schema, [])
    directory = make_directory(schema, ["carol", "alice", "bob"], {})
    assert fa.domain_users(directory.conn, "example.org", domain(schema)) == ["alice", "bob", "carol"]


def test_domain_users_hides_the_hidden_users(fa, hide, make_directory, schema):
    hide(schema, ["bob", "dave"])
    directory = make_directory(schema, ["carol", "alice", "bob", "dave"], {})
    assert fa.domain_users(directory.conn, "example.org", domain(schema)) == ["alice", "carol"]


def test_domain_users_empty_directory(fa, hide, make_directory, schema):
    hide(schema, [])
    directory = make_directory(schema, [], {})
    assert fa.domain_users(directory.conn, "example.org", domain(schema)) == []


def test_domain_users_ignores_other_entries(fa, hide, make_directory, schema):
    # The group and the service account are not users
    hide(schema, [])
    directory = make_directory(schema, ["alice"], {"team": {"members": ["alice"]}})
    assert fa.domain_users(directory.conn, "example.org", domain(schema)) == ["alice"]


def test_domain_users_error_gives_none(fa, hide, make_directory, schema, capsys):
    hide(schema, [])
    directory = make_directory(schema, ["alice"], {})
    directory.fail_at = 1
    assert fa.domain_users(directory.conn, "example.org", domain(schema)) is None
    assert "Cannot list the users of example.org" in capsys.readouterr().err


# group_members


def test_group_members_sorted(fa, make_directory, schema):
    directory = make_directory(schema, ["alice", "bob", "carol"], {"team": {"members": ["carol", "alice"]}})
    assert fa.group_members(directory.conn, domain(schema), "team") == ["alice", "carol"]


def test_group_members_only_this_group(fa, make_directory, schema):
    directory = make_directory(schema, ["alice", "bob"], {"team": {"members": ["alice"]}, "other": {"members": ["bob"]}})
    assert fa.group_members(directory.conn, domain(schema), "team") == ["alice"]


def test_group_members_empty_group(fa, make_directory, schema):
    directory = make_directory(schema, ["alice"], {"team": {"members": []}})
    members = fa.group_members(directory.conn, domain(schema), "team")
    assert members == []
    assert members != "missing"


def test_group_members_missing_group(fa, make_directory, schema, capsys):
    directory = make_directory(schema, ["alice"], {"team": {"members": ["alice"]}})
    assert fa.group_members(directory.conn, domain(schema), "nope") == "missing"
    assert "Group nope not found" in capsys.readouterr().err


def test_group_members_missing_group_in_an_empty_directory(fa, make_directory, schema):
    directory = make_directory(schema, [], {})
    assert fa.group_members(directory.conn, domain(schema), "team") == "missing"


def test_group_members_ad_nested_groups(fa, make_directory):
    directory = make_directory("ad", ["alice", "bob", "carol", "dave"], {
        "all": {"members": ["alice"], "groups": ["sub"]},
        "sub": {"members": ["bob"], "groups": ["deep"]},
        "deep": {"members": ["carol"]},
        "outside": {"members": ["dave"]},
    })
    assert fa.group_members(directory.conn, domain("ad"), "all") == ["alice", "bob", "carol"]
    assert fa.group_members(directory.conn, domain("ad"), "sub") == ["bob", "carol"]


def test_group_members_ad_filters(fa, make_directory):
    directory = make_directory("ad", ["alice"], {"team": {"members": ["alice"]}})
    fa.group_members(directory.conn, domain("ad"), "team")
    assert [(f, a) for _, f, a in directory.searches] == [
        ("(&(objectClass=group)(cn=team))", ["cn"]),
        ("(&(objectClass=user)(objectCategory=person)"
         "(memberOf:1.2.840.113556.1.4.1941:=CN=team,OU=Groups,dc=example,dc=org))", ["sAMAccountName"]),
    ]


def test_group_members_ad_nested_rule_gets_the_escaped_dn(fa, make_directory):
    directory = make_directory("ad", ["alice"], {"dev (x)*": {"members": ["alice"]}})
    assert fa.group_members(directory.conn, domain("ad"), "dev (x)*") == ["alice"]
    assert directory.searches[0][1] == "(&(objectClass=group)(cn=dev \\28x\\29\\2a))"
    assert directory.searches[1][1] == (
        "(&(objectClass=user)(objectCategory=person)"
        "(memberOf:1.2.840.113556.1.4.1941:=CN=dev \\28x\\29\\2a,OU=Groups,dc=example,dc=org))")


def test_group_members_openldap_filter(fa, make_directory):
    directory = make_directory("rfc2307", ["alice"], {"team": {"members": ["alice"]}})
    fa.group_members(directory.conn, domain("rfc2307"), "team")
    assert [(f, a) for _, f, a in directory.searches] == [
        ("(&(objectClass=posixGroup)(cn=team))", ["memberUid"])]


GROUPS = {
    "dev*": {"members": ["alice"]},
    "dev": {"members": ["bob"]},
    "d(e)v": {"members": ["carol"]},
    "back\\slash": {"members": ["dave"]},
}


@pytest.mark.parametrize("name,expected", [
    ("dev*", ["alice"]),
    ("dev", ["bob"]),
    ("d(e)v", ["carol"]),
    ("back\\slash", ["dave"]),
])
def test_group_members_special_characters_in_the_name(fa, make_directory, schema, name, expected):
    directory = make_directory(schema, ["alice", "bob", "carol", "dave"], GROUPS)
    assert fa.group_members(directory.conn, domain(schema), name) == expected


@pytest.mark.parametrize("name", ["d*", "*", "d(*)v", "(cn=dev)", "dev)(cn=*"])
def test_group_members_name_is_not_a_filter(fa, make_directory, schema, name):
    # A wildcard or a bracket in the name must not match other groups
    directory = make_directory(schema, ["alice", "bob", "carol", "dave"], GROUPS)
    assert fa.group_members(directory.conn, domain(schema), name) == "missing"


def test_group_members_special_characters_in_the_member_name(fa, make_directory):
    # The members of an OpenLDAP group come back as they are stored
    directory = make_directory("rfc2307", [], {"team": {"members": ["o'brien", "j.doe", "a b"]}})
    assert fa.group_members(directory.conn, domain("rfc2307"), "team") == ["a b", "j.doe", "o'brien"]


@pytest.mark.parametrize("fail_at", [1, 2])
def test_group_members_ad_error_gives_none_at_each_call(fa, make_directory, capsys, fail_at):
    directory = make_directory("ad", ["alice"], {"team": {"members": ["alice"]}})
    directory.fail_at = fail_at
    assert fa.group_members(directory.conn, domain("ad"), "team") is None
    assert len(directory.searches) == fail_at
    assert "Cannot read the group team" in capsys.readouterr().err


def test_group_members_openldap_error_gives_none(fa, make_directory, capsys):
    directory = make_directory("rfc2307", ["alice"], {"team": {"members": ["alice"]}})
    directory.fail_at = 1
    assert fa.group_members(directory.conn, domain("rfc2307"), "team") is None
    assert "Cannot read the group team" in capsys.readouterr().err


# access_clause


def test_access_clause_nobody_denies_all(fa, schema):
    assert fa.access_clause(domain(schema), []) == "(&(uid=*)(!(uid=*)))"


def test_access_clause_nobody_matches_no_user(fa, make_directory, schema):
    directory = make_directory(schema, ["alice", "bob"], {})
    user_class = fa.user_classes(domain(schema))[0]
    clause = fa.access_clause(domain(schema), [])
    directory.real_search(BASE, f"(&{user_class}{clause})", attributes=["cn"])
    assert directory.conn.entries == []


def test_access_clause_one_member(fa):
    assert fa.access_clause(domain("rfc2307"), ["alice"]) == "(|(uid=alice))"
    assert fa.access_clause(domain("ad"), ["alice"]) == "(|(sAMAccountName=alice))"


def test_access_clause_several_members_keep_their_order(fa):
    assert fa.access_clause(domain("rfc2307"), ["bob", "alice", "carol"]) == (
        "(|(uid=bob)(uid=alice)(uid=carol))")
    assert fa.access_clause(domain("ad"), ["bob", "alice"]) == (
        "(|(sAMAccountName=bob)(sAMAccountName=alice))")


def test_access_clause_escapes_special_characters(fa, schema):
    attr = LOGIN_ATTR[schema]
    clause = fa.access_clause(domain(schema), ["a*b", "c(d)", "e\\f", "g)(uid=*"])
    assert clause == (f"(|({attr}=a\\2ab)({attr}=c\\28d\\29)({attr}=e\\5cf)({attr}=g\\29\\28uid=\\2a))")


def test_access_clause_special_login_matches_only_that_user(fa, make_directory, schema):
    directory = make_directory(schema, ["alice", "a*", "a(b)"], {})
    user_class = fa.user_classes(domain(schema))[0]
    clause = fa.access_clause(domain(schema), ["a*", "a(b)"])
    directory.real_search(BASE, f"(&{user_class}{clause})", attributes=[LOGIN_ATTR[schema]])
    assert sorted(str(e[LOGIN_ATTR[schema]]) for e in directory.conn.entries) == ["a(b)", "a*"]


# connect


@pytest.fixture
def connection(fa, monkeypatch):
    calls = []

    def fake(*args, **kwargs):
        calls.append((args, kwargs))
        return "connection"

    monkeypatch.setattr(fa, "Connection", fake)
    return calls


def test_connect_arguments(fa, connection):
    assert fa.connect(domain("rfc2307", port="20001")) == "connection"
    (args, kwargs), = connection
    server, user, password = args
    assert (server.host, server.port, server.connect_timeout) == ("10.0.0.1", 20001, 5)
    assert (user, password) == (BIND_DN, BIND_PASSWORD)
    # auto_bind makes a wrong password fail here, not later at the first search
    assert kwargs["auto_bind"] is True
    assert kwargs["receive_timeout"] == 10


@pytest.mark.parametrize("error", [
    ldap3.core.exceptions.LDAPBindError("invalidCredentials"),
    ldap3.core.exceptions.LDAPSocketOpenError("connection refused"),
    ValueError("bad port"),
])
def test_connect_failure_gives_none(fa, monkeypatch, capsys, error):
    def refuse(*args, **kwargs):
        raise error

    monkeypatch.setattr(fa, "Connection", refuse)
    assert fa.connect(domain("rfc2307")) is None
    assert "Cannot bind to the user domain" in capsys.readouterr().err
