#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""A clone, a move and a restore are identical copies without a certificate, and a domain that comes back is bound."""

import io
import json
import os
import runpy
import sys
import types

import agent
import pytest
from conftest import ROOT

HOST = "rss.example.org"
DOMAIN = "ldap.example.org"
SOURCE = {"TRAEFIK_HOST": HOST, "TRAEFIK_LETS_ENCRYPT": "True", "USER_DOMAIN": DOMAIN, "ACCESS_GROUP": "readers",
          "ADMIN_GROUP": "admins", "FRESHRSS_API_ENABLED": "no", "FRESHRSS_REFRESH_MINUTES": "60"}
COPY = {"host": HOST, "lets_encrypt": False, "user_domain": DOMAIN, "access_group": "readers",
        "admin_group": "admins", "api_enabled": False, "refresh_minutes": 60}
APPLY = ("runagent", "freshrss-apply-config")


@pytest.fixture
def script(tmp_path, monkeypatch, capsys):
    """Run one script of imageroot with a fake cluster, and give back what it did."""
    monkeypatch.chdir(tmp_path)

    def run(name, data, env, domains=(), bound=(), host_in_use=False, route=None):
        done = types.SimpleNamespace(code=0, env={}, tasks=[], binds=[], helpers=[], output=None)

        def run_task(**kwargs):
            done.tasks.append(kwargs)
            return {"exit_code": 0}

        def helper(*args):
            done.helpers.append(args)
            return types.SimpleNamespace(check_returncode=lambda: None)

        def assert_exp(exp, message=""):
            if not exp:
                raise SystemExit(2)

        monkeypatch.setattr(agent.ldapproxy, "Ldapproxy", lambda: types.SimpleNamespace(
            get_domains_list=lambda: list(domains), get_domain=lambda name: {"port": "20000"}))
        monkeypatch.setattr(agent.tasks, "run", run_task, raising=False)
        for key, value in {
            "assert_exp": assert_exp,
            "set_env": done.env.__setitem__,
            "dump_env": lambda: None,
            "set_weight": lambda *args: None,
            "set_status": lambda status: None,
            "redis_connect": lambda **kwargs: None,
            "get_bound_domain_list": lambda rdb: list(bound),
            "bind_user_domains": lambda names, check=False: done.binds.append(names),
            "http_route_in_use": lambda domain: host_in_use,
            "get_route": lambda module_id: route or {},
            "run_helper": helper,
        }.items():
            monkeypatch.setattr(agent, key, value, raising=False)
        monkeypatch.setattr(os, "environ", {"AGENT_ID": "module/freshrss2", "MODULE_ID": "freshrss2", **env})
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(data)))
        try:
            runpy.run_path(str(ROOT / "imageroot" / name), run_name="__main__")
        except SystemExit as stop:
            done.code = stop.code or 0
        out = capsys.readouterr().out
        done.output = json.loads(out) if out else None
        return done

    return run


def test_restore_is_an_identical_copy(script):
    done = script("actions/restore-module/50configure", {"environment": SOURCE}, {})
    assert [t["data"] for t in done.tasks] == [COPY]


def test_restore_saves_no_certificate(script):
    done = script("actions/restore-module/06copyenv", {"environment": SOURCE}, {})
    assert done.env == {**SOURCE, "TRAEFIK_LETS_ENCRYPT": False}


@pytest.mark.parametrize("replace", [False, True])
def test_clone_and_move_are_identical_copies(script, replace):
    done = script("actions/clone-module/50configure", {"replace": replace}, SOURCE)
    assert [t["data"] for t in done.tasks] == [COPY]
    assert done.env == {"TRAEFIK_LETS_ENCRYPT": False}


@pytest.mark.parametrize("name", ["restore-module", "clone-module"])
def test_a_never_configured_instance_is_not_configured(script, name):
    assert script(f"actions/{name}/50configure", {"environment": {"TRAEFIK_HOST": ""}}, {}).tasks == []


def validate(script, env, **kwargs):
    return script("actions/configure-module/01validation", {"host": HOST, "user_domain": DOMAIN}, env, **kwargs)


def test_the_saved_host_and_domain_are_accepted(script):
    # The source still has a route on this host, and the domain is not in the cluster
    assert validate(script, SOURCE, host_in_use=True).code == 0


def test_the_host_of_our_own_route_is_accepted(script):
    assert validate(script, {}, domains=[DOMAIN], host_in_use=True, route={"host": HOST}).code == 0


@pytest.mark.parametrize("saved", ["", "old.example.org"])
def test_a_new_host_used_elsewhere_is_refused(script, saved):
    done = validate(script, {"TRAEFIK_HOST": saved}, domains=[DOMAIN], host_in_use=True)
    assert (done.code, done.output[0]["error"]) == (3, "domain_already_used_in_traefik")


@pytest.mark.parametrize("saved", ["", "other.example.org"])
def test_a_new_unknown_domain_is_refused(script, saved):
    done = validate(script, {"USER_DOMAIN": saved})
    assert (done.code, done.output[0]["error"]) == (3, "user_domain_not_found")


@pytest.mark.parametrize("domains, binds", [([DOMAIN], [[DOMAIN]]), ([], [])])
def test_a_missing_domain_is_not_bound(script, domains, binds):
    done = script("actions/configure-module/30bind_user_domains", None, SOURCE, domains=domains)
    assert (done.code, done.binds) == (0, binds)


def event(script, data, env=SOURCE, **kwargs):
    return script("bin/freshrss-domain-changed", data, env, **kwargs)


@pytest.mark.parametrize("data", [{"domain": DOMAIN}, {"domains": [DOMAIN]}])
def test_a_domain_that_comes_back_is_bound(script, data):
    done = event(script, data, domains=[DOMAIN])
    assert (done.binds, done.helpers) == ([[DOMAIN]], [APPLY])


def test_a_bound_domain_is_not_bound_again(script):
    # A bind makes the providers send the event again: it would never end
    done = event(script, {"domain": DOMAIN}, domains=[DOMAIN], bound=[DOMAIN])
    assert (done.binds, done.helpers) == ([], [APPLY])


def test_a_domain_that_goes_away_closes_the_access(script):
    done = event(script, {"domain": DOMAIN})
    assert (done.binds, done.helpers) == ([], [APPLY])


@pytest.mark.parametrize("data, env", [
    ({"domain": "other.example.org"}, SOURCE), ({"domain": ""}, {}), ({"domain": DOMAIN}, {"USER_DOMAIN": DOMAIN})])
def test_other_events_are_ignored(script, data, env):
    done = event(script, data, env, domains=[DOMAIN])
    assert (done.code, done.binds, done.helpers) == (0, [], [])


REQUEST = {**COPY, "host": "new.example.org", "lets_encrypt": True}


def save(script, monkeypatch, refused):
    """Run the steps that set the routes and save the settings, in their order, up to the first failure."""
    routes, saved = [], {}

    def set_route(route):
        if refused:
            raise SystemExit(2)
        routes.append(route)

    monkeypatch.setattr(agent, "set_route", set_route, raising=False)
    names = sorted(p.name for p in (ROOT / "imageroot/actions/configure-module").iterdir())
    for name in names:
        if name.endswith(("configure_traefik", "configure_environment_vars")):
            done = script("actions/configure-module/" + name, REQUEST, {**SOURCE, "TCP_PORTS": "20005,20006"})
            saved.update(done.env)
            if done.code:
                break
    return routes, saved


def test_a_refused_certificate_saves_nothing(script, monkeypatch):
    assert save(script, monkeypatch, refused=True) == ([], {})


def test_the_routes_use_the_new_host(script, monkeypatch):
    routes, saved = save(script, monkeypatch, refused=False)
    assert [r["host"] for r in routes] == ["new.example.org"] * 2
    assert (saved["TRAEFIK_HOST"], saved["TRAEFIK_LETS_ENCRYPT"]) == ("new.example.org", True)
