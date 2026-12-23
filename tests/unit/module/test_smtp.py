#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""The smarthost given to FreshRSS, and how the settings reach the container."""

import json
import os
import stat
import subprocess
import sys

import pytest

HOST = "rss.example.org"


def smarthost(**values):
    conf = {"port": 587, "host": "smtp.example.com", "username": "", "password": "", "enabled": True,
            "encrypt_smtp": "starttls", "tls_verify": True}
    conf.update(values)
    return conf


@pytest.fixture
def core(fa, monkeypatch):
    """Call core(conf) to set what the core returns for the smarthost."""
    seen = []

    def apply(conf):
        def redis_connect(use_replica=False):
            seen.append(("redis_connect", use_replica))
            return "rdb"

        def get_smarthost_settings(rdb):
            seen.append(("get_smarthost_settings", rdb))
            return conf

        monkeypatch.setattr(fa.agent, "redis_connect", redis_connect)
        monkeypatch.setattr(fa.agent, "get_smarthost_settings", get_smarthost_settings)
        return seen
    return apply


def expected(**values):
    smtp = {"hostname": HOST, "host": "smtp.example.com", "port": 587, "auth": False, "auth_type": "",
            "username": "", "password": "", "secure": "tls", "auto_tls": True, "from": f"noreply@{HOST}"}
    smtp.update(values)
    return smtp


def test_no_smarthost_on_the_node(fa, core):
    # What the core returns when cluster/smarthost does not exist
    core({"port": 587, "host": "", "username": "", "password": "", "enabled": False,
          "encrypt_smtp": "starttls", "tls_verify": True})
    assert fa.smtp_settings(HOST) is None


def test_smarthost_reads_the_replica(fa, core):
    seen = core(smarthost())
    fa.smtp_settings(HOST)
    assert seen == [("redis_connect", True), ("get_smarthost_settings", "rdb")]


def test_disabled_smarthost(fa, core):
    core(smarthost(enabled=False))
    assert fa.smtp_settings(HOST) is None


def test_enabled_smarthost_without_host(fa, core):
    core(smarthost(host=""))
    assert fa.smtp_settings(HOST) is None


@pytest.mark.parametrize("local", ["127.0.0.1", "localhost"])
def test_local_smarthost_is_reached_through_the_node_name(fa, core, local):
    core(smarthost(host=local, port=25, encrypt_smtp="none"))
    assert fa.smtp_settings(HOST) == expected(host="cluster-localnode", port=25, secure="", auto_tls=False)


def test_remote_smarthost_keeps_its_host(fa, core):
    core(smarthost(host="10.1.2.3"))
    assert fa.smtp_settings(HOST)["host"] == "10.1.2.3"


@pytest.mark.parametrize("encrypt,secure,auto_tls", [
    ("tls", "ssl", True),
    ("starttls", "tls", True),
    ("none", "", False),
])
def test_encryption_choices(fa, core, encrypt, secure, auto_tls):
    core(smarthost(encrypt_smtp=encrypt, port=465))
    assert fa.smtp_settings(HOST) == expected(port=465, secure=secure, auto_tls=auto_tls)


def test_with_a_user(fa, core):
    core(smarthost(username="mailer", password="p@ss word"))
    assert fa.smtp_settings(HOST) == expected(auth=True, username="mailer", password="p@ss word")


def test_without_a_user(fa, core):
    core(smarthost(username="", password=""))
    smtp = fa.smtp_settings(HOST)
    assert smtp["auth"] is False
    assert (smtp["username"], smtp["password"]) == ("", "")


def test_port_is_a_number(fa, core):
    core(smarthost(port="2525"))
    assert fa.smtp_settings(HOST)["port"] == 2525


@pytest.mark.parametrize("broken", ["redis_connect", "get_smarthost_settings"])
def test_a_failing_core_call_stops_the_run_before_the_settings(run, broken):
    # A silent None here would clear the SMTP settings of FreshRSS
    def fail(*args, **kwargs):
        raise ConnectionError("redis is down")

    run.monkeypatch.setattr(run.fa.agent, broken, fail)
    with pytest.raises(ConnectionError):
        run.go()
    assert run.settings == []


def test_main_gives_the_smarthost_to_the_settings(run):
    run.smarthost = {"port": "465", "host": "smtp.example.com", "username": "mailer", "password": "pw",
                     "enabled": True, "encrypt_smtp": "tls", "tls_verify": True}
    run.go()
    assert run.settings[0]["smtp"] == expected(port=465, auth=True, username="mailer", password="pw",
                                               secure="ssl")


def test_main_without_smarthost_gives_none(run):
    run.go()
    assert run.settings[0]["smtp"] is None


def test_the_smtp_password_is_not_in_a_command_or_a_file(run):
    run.smarthost = {"port": "587", "host": "smtp.example.com", "username": "mailer", "password": "s3cret-pw",
                     "enabled": True, "encrypt_smtp": "starttls", "tls_verify": True}
    run.go()
    for path in run.root.rglob("*"):
        if path.is_file():
            assert "s3cret-pw" not in path.read_text(), path
    assert "s3cret-pw" not in json.dumps(run.helper_calls())


# apply_settings


@pytest.fixture
def container(fa, tmp_path, monkeypatch):
    """Fake podman: keeps what the container would see, at the time of the call."""
    monkeypatch.setenv("AGENT_INSTALL_DIR", str(tmp_path / "install"))
    (tmp_path / "install/etc").mkdir(parents=True)
    (tmp_path / "install/etc/apply-settings.php").write_text("<?php echo 'php script';\n")
    (tmp_path / "secrets").mkdir()
    seen = {}

    def podman(args, **kwargs):
        env_file = args[args.index("--env-file") + 1]
        seen["args"] = list(args)
        seen["kwargs"] = kwargs
        seen["env_file"] = env_file
        seen["env_text"] = open(env_file).read()
        seen["env_mode"] = stat.S_IMODE(os.stat(env_file).st_mode)
        seen["stdin"] = kwargs["stdin"].read()
        seen["stderr_is_stdout"] = kwargs["stdout"] is sys.stderr
        if seen.get("fail"):
            raise subprocess.CalledProcessError(1, args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(subprocess, "run", podman)
    return seen


def test_apply_settings_command(fa, container):
    fa.apply_settings({"base_url": "https://rss.example.org"})
    args = container["args"]
    assert args[:6] == ["podman", "exec", "-i", "-u", "www-data", "--env-file"]
    assert args[7:] == ["freshrss-app", "php"]
    assert container["kwargs"]["check"] is True
    assert container["stdin"] == "<?php echo 'php script';\n"
    assert container["stderr_is_stdout"] is True


def test_apply_settings_file_is_private_and_in_secrets(fa, container, tmp_path):
    fa.apply_settings({"smtp": {"password": "pw"}})
    assert container["env_mode"] == 0o600
    assert os.path.dirname(container["env_file"]) == str(tmp_path / "secrets")
    line, = container["env_text"].splitlines()
    assert line.startswith("NS8_SETTINGS=")
    assert json.loads(line[len("NS8_SETTINGS="):]) == {"smtp": {"password": "pw"}}


def test_apply_settings_password_is_not_in_the_arguments(fa, container):
    fa.apply_settings({"smtp": {"password": "s3cret-pw"}})
    assert "s3cret-pw" not in " ".join(container["args"])
    assert "s3cret-pw" in container["env_text"]


def test_apply_settings_file_is_removed_after(fa, container, tmp_path):
    fa.apply_settings({"smtp": {"password": "pw"}})
    assert os.listdir(tmp_path / "secrets") == []


def test_apply_settings_file_is_removed_after_a_failure(fa, container, tmp_path):
    container["fail"] = True
    with pytest.raises(subprocess.CalledProcessError):
        fa.apply_settings({"smtp": {"password": "pw"}})
    assert os.listdir(tmp_path / "secrets") == []


def test_apply_settings_special_characters_stay_on_one_line(fa, container):
    settings = {"smtp": {"password": 'p"a\nss$x\\'}}
    fa.apply_settings(settings)
    line, = container["env_text"].splitlines()
    assert json.loads(line[len("NS8_SETTINGS="):]) == settings
