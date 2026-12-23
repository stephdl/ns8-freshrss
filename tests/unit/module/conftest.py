#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import importlib.machinery
import importlib.util
import os
import pathlib
import re
import socket
import subprocess
import sys
import urllib.request

import ldap3
import pytest
from ldap3.utils.conv import escape_filter_chars
from ldap3.utils.dn import escape_rdn

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/unit/stubs"))

# Imported here so the stub is the agent of every test, never found by luck
import agent  # noqa: E402,F401
import agent.ldapproxy  # noqa: E402,F401

SCRIPT = ROOT / "imageroot/bin/freshrss-apply-config"
BASE = "dc=example,dc=org"
BIND_DN = "cn=svc," + BASE
BIND_PASSWORD = "svc-password"
# Taken before the guard below replaces it: the fake directory needs the real class
REAL_CONNECTION = ldap3.Connection


@pytest.fixture(autouse=True)
def guards(monkeypatch):
    """A test never runs a real command, opens a real connection or reaches a network."""
    def not_faked(*args, **kwargs):
        pytest.fail(f"command not faked by this test: {args}")

    def no_network(*args, **kwargs):
        pytest.fail(f"network access not allowed in a test: {args}")

    for name in ("run", "Popen"):
        monkeypatch.setattr(subprocess, name, not_faked)
    monkeypatch.setattr(os, "system", not_faked)
    monkeypatch.setattr(urllib.request, "urlopen", no_network)
    monkeypatch.setattr(ldap3, "Connection", no_network)
    for name in ("connect", "connect_ex", "sendto"):
        monkeypatch.setattr(socket.socket, name, no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)


@pytest.fixture
def fa(tmp_path, monkeypatch):
    """The script, loaded without running it, in an empty state directory."""
    for key in list(os.environ):
        if key in ("USER_DOMAIN", "TRAEFIK_HOST", "ACCESS_GROUP", "ADMIN_GROUP") or key.startswith("FRESHRSS_"):
            monkeypatch.delenv(key)
    # Every path of the script is relative to its state directory
    monkeypatch.chdir(tmp_path)
    loader = importlib.machinery.SourceFileLoader("freshrss_apply_config", str(SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class Directory:
    """A small fake directory on the mock connection of ldap3, so the real filters of the script run."""

    def __init__(self, schema, users, groups):
        """Users are login names. Groups map a name to {"members": [...], "groups": [...]}:
        on AD, the members of a listed group count as members too."""
        self.schema = schema
        self.groups = groups
        self.server = ldap3.Server("ldap.test", get_info=ldap3.NONE)
        self.conn = REAL_CONNECTION(self.server, user=BIND_DN, password=BIND_PASSWORD,
                                    client_strategy=ldap3.MOCK_SYNC, raise_exceptions=True)
        self.conn.strategy.add_entry(BIND_DN, {"userPassword": BIND_PASSWORD, "objectClass": ["top"]})
        self.conn.bind()
        for uid in users:
            self.add_user(uid)
        for name, group in groups.items():
            self.add_group(name, group)
        # Every (base, filter, attributes) the script searched with
        self.searches = []
        # Set to a number of searches: the directory fails from this one on
        self.fail_at = None
        self.real_search = self.conn.search
        self.conn.search = self.search

    def group_dn(self, name):
        # A real DN escapes its own special characters
        name = escape_rdn(name)
        if self.schema == "ad":
            return f"CN={name},OU=Groups,{BASE}"
        return f"cn={name},ou=groups,{BASE}"

    def add_user(self, uid):
        if self.schema == "ad":
            direct = [self.group_dn(n) for n, g in self.groups.items() if uid in g.get("members", [])]
            self.conn.strategy.add_entry(f"CN={uid},OU=People,{BASE}", {
                "objectClass": ["top", "person", "organizationalPerson", "user"],
                "objectCategory": "person", "sAMAccountName": uid, "memberOf": direct})
        else:
            self.conn.strategy.add_entry(f"uid={uid},ou=people,{BASE}", {
                "objectClass": ["top", "posixAccount", "inetOrgPerson"], "uid": uid, "cn": uid})

    def add_group(self, name, group):
        if self.schema == "ad":
            self.conn.strategy.add_entry(self.group_dn(name), {"objectClass": ["top", "group"], "cn": name})
            return
        attributes = {"objectClass": ["top", "posixGroup"], "cn": name}
        if group.get("members"):
            attributes["memberUid"] = list(group["members"])
        self.conn.strategy.add_entry(self.group_dn(name), attributes)

    def search(self, base, search_filter, **kwargs):
        self.searches.append((base, search_filter, kwargs.get("attributes")))
        if self.fail_at is not None and len(self.searches) >= self.fail_at:
            raise ldap3.core.exceptions.LDAPSocketReceiveError("directory is down")
        return self.real_search(base, self.expand_not_or(self.expand_chain_rule(search_filter)), **kwargs)

    @staticmethod
    def expand_not_or(search_filter):
        """The mock of ldap3 2.9.1 answers wrongly to a NOT of an OR with two items: use De Morgan."""
        def expand(match):
            return "".join("(!" + item + ")" for item in re.findall(r"\([^()]*\)", match.group(1)))

        return re.sub(r"\(!\(\|((?:\([^()]*\))+)\)\)", expand, search_filter)

    def expand_chain_rule(self, search_filter):
        """The mock does not know the nested group rule of AD: do here what AD does."""
        marker = "(memberOf:1.2.840.113556.1.4.1941:="
        if marker not in search_filter:
            return search_filter
        start = search_filter.index(marker)
        end = search_filter.index(")", start + len(marker))
        escaped = search_filter[start + len(marker):end]
        found = [n for n in self.groups if escape_filter_chars(self.group_dn(n)) == escaped]
        if not found:
            # The filter holds another DN than the group asked for: the mock answers nothing
            return "(cn=no-such-entry-in-the-test-directory)"
        inside = {found[0]}
        todo = [found[0]]
        while todo:
            for child in self.groups[todo.pop()].get("groups", []):
                if child not in inside:
                    inside.add(child)
                    todo.append(child)
        clause = "(|" + "".join("(memberOf=" + escape_filter_chars(self.group_dn(n)) + ")"
                                for n in sorted(inside)) + ")"
        return search_filter[:start] + clause + search_filter[end + 1:]


@pytest.fixture
def make_directory():
    """Build a fake directory of the given schema, with its users and groups."""
    return Directory
