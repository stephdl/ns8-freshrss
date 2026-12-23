#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""A call that a test did not fake must fail it, even where the module catches every Exception."""

import os
import socket
import subprocess
import urllib.request

import ldap3
import pytest

DOMAIN = {"schema": "rfc2307", "base_dn": "dc=example,dc=org", "host": "10.0.0.1", "port": "389",
          "bind_dn": "cn=svc,dc=example,dc=org", "bind_password": "pw"}


def swallow(call):
    try:
        call()
    except Exception:
        pass


def test_script_loads_without_running(fa, tmp_path):
    assert fa.__name__ != "__main__"
    assert callable(fa.main)
    # main creates its lock file and folders first: none of them exists
    assert os.listdir(tmp_path) == []


def test_agent_call_not_faked(fa):
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: fa.smtp_settings("host"))


def test_unknown_agent_name_not_faked(fa):
    # The stub does not define these, and a plain AttributeError would be swallowed
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: fa.agent.unset_env("X"))
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: fa.agent.assert_exp(False))
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: fa.agent.tasks.run("module/x", "action"))


def test_ldapproxy_not_faked(fa):
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: fa.domain_users(None, "example.org", DOMAIN))


def test_dunder_names_stay_attribute_errors(fa):
    assert not hasattr(fa.agent, "__wrapped__")
    assert not hasattr(fa.agent.tasks, "__wrapped__")


@pytest.mark.parametrize("call", [
    lambda: subprocess.run(["true"]),
    lambda: subprocess.Popen(["true"]),
    lambda: os.system("true"),
])
def test_command_not_faked(fa, call):
    with pytest.raises(pytest.fail.Exception, match="command not faked"):
        swallow(call)


def test_apply_settings_runs_no_command(fa, tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_INSTALL_DIR", str(tmp_path))
    (tmp_path / "etc").mkdir()
    (tmp_path / "etc" / "apply-settings.php").write_text("<?php\n")
    (tmp_path / "secrets").mkdir()
    with pytest.raises(pytest.fail.Exception, match="command not faked"):
        swallow(lambda: fa.apply_settings({}))


@pytest.mark.parametrize("call", [
    lambda: socket.socket().connect(("127.0.0.1", 9)),
    lambda: socket.socket().connect_ex(("127.0.0.1", 9)),
    lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"x", ("127.0.0.1", 9)),
    lambda: socket.getaddrinfo("localhost", 9),
    lambda: urllib.request.urlopen("http://127.0.0.1:9/"),
])
def test_network_not_allowed(fa, call):
    with pytest.raises(pytest.fail.Exception, match="network access not allowed"):
        swallow(call)


def test_directory_connection_not_faked(fa):
    # connect catches every Exception: the failure must still reach the test
    with pytest.raises(pytest.fail.Exception, match="network access not allowed"):
        swallow(lambda: fa.connect(DOMAIN))


def test_http_probe_not_faked(fa, monkeypatch):
    # wait_for_freshrss catches OSError and sleeps: it must fail at the first try
    monkeypatch.setattr(fa.time, "sleep", lambda s: pytest.fail("the test must not sleep"))
    with pytest.raises(pytest.fail.Exception, match="network access not allowed"):
        fa.wait_for_freshrss("8080")


def test_ldap3_connection_is_guarded():
    with pytest.raises(pytest.fail.Exception, match="network access not allowed"):
        ldap3.Connection(ldap3.Server("ldap.test"))
