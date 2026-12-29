#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""main(): who may sign in and who is admin, when the directory or the domain is gone, and the run order."""

import fcntl

import pytest

DENY_ALL = "(&(uid=*)(!(uid=*)))"
READERS = "(&(objectClass=posixAccount)(|(uid=alice)(uid=bob)))"
DENIED = f"(&(objectClass=posixAccount){DENY_ALL})"
RESTART = ("systemctl", "--user", "-T", "try-restart", "freshrss-app.service", "dex-app.service")


# Directory down: keep the last access of the same group


def test_directory_down_keeps_the_clause_of_the_same_group(run):
    run.set_env(ACCESS_GROUP="readers")
    run.go()
    assert run.dex_filter() == READERS
    run.directory_up = False
    run.go()
    assert run.dex_filter() == READERS
    assert run.file("dex/access-clause") == "readers\n(|(uid=alice)(uid=bob))\n"
    # Unknown, not empty: FreshRSS keeps its accounts as they are
    assert run.settings[0]["allowed"] is None


def test_directory_down_other_group_denies_all(run):
    run.set_env(ACCESS_GROUP="readers")
    run.go()
    run.set_env(ACCESS_GROUP="others")
    run.directory_up = False
    run.go()
    assert run.dex_filter() == DENIED
    assert run.file("dex/access-clause") == f"others\n{DENY_ALL}\n"


def test_directory_down_group_with_the_same_start_denies_all(run):
    run.set_env(ACCESS_GROUP="readers")
    run.go()
    run.set_env(ACCESS_GROUP="reader")
    run.directory_up = False
    run.go()
    assert run.dex_filter() == DENIED


def test_directory_down_without_saved_clause_denies_all(run):
    run.set_env(ACCESS_GROUP="readers")
    run.directory_up = False
    run.go()
    assert run.dex_filter() == DENIED
    assert run.settings[0]["allowed"] is None


def test_directory_down_after_a_run_without_group_denies_all(run):
    run.go()
    run.set_env(ACCESS_GROUP="readers")
    run.directory_up = False
    run.go()
    assert run.dex_filter() == DENIED


def test_directory_down_without_group_keeps_everybody(run):
    run.directory_up = False
    run.go()
    assert run.dex_filter() == "(&(objectClass=posixAccount))"
    assert run.settings[0]["allowed"] is None


def test_group_search_fails_keeps_the_clause_of_the_same_group(run):
    run.set_env(ACCESS_GROUP="readers")
    run.go()
    run.fail_at = 1
    run.go()
    assert run.dex_filter() == READERS
    assert run.settings[0]["allowed"] is None


def test_directory_down_keeps_the_admins(run):
    run.set_env(ACCESS_GROUP="readers", ADMIN_GROUP="admins")
    run.go()
    assert run.settings[0]["admins"] == ["alice"]
    run.directory_up = False
    run.go()
    assert run.settings[0]["admins"] is None
    assert run.file("freshrss/admins") == "alice\n"
    assert run.settings[0]["default_user"] == "alice"


def test_admin_search_fails_keeps_the_admins(run):
    # Search 1 reads the users, search 2 the admin group
    run.set_env(ADMIN_GROUP="admins")
    run.go()
    run.fail_at = 2
    run.go()
    assert run.settings[0]["admins"] is None
    assert run.settings[0]["allowed"] == ["alice", "bob", "carol"]
    assert run.file("freshrss/admins") == "alice\n"


# Access group


def test_access_group_members_only(run):
    run.set_env(ACCESS_GROUP="readers")
    run.go()
    assert run.dex_filter() == READERS
    assert run.settings[0]["allowed"] == ["alice", "bob"]


def test_access_group_missing_gives_nobody(run):
    run.set_env(ACCESS_GROUP="typo")
    run.go()
    assert run.dex_filter() == DENIED
    assert run.settings[0]["allowed"] == []


def test_access_group_empty_gives_nobody(run):
    run.groups = {"readers": {"members": []}}
    run.set_env(ACCESS_GROUP="readers")
    run.go()
    assert run.dex_filter() == DENIED
    assert run.settings[0]["allowed"] == []


def test_access_group_missing_then_directory_down_stays_closed(run):
    run.set_env(ACCESS_GROUP="typo")
    run.go()
    run.directory_up = False
    run.go()
    assert run.dex_filter() == DENIED


def test_no_access_group_allows_every_user(run):
    run.go()
    assert run.dex_filter() == "(&(objectClass=posixAccount))"
    assert run.settings[0]["allowed"] == ["alice", "bob", "carol"]
    assert run.file("dex/access-clause") == "\n\n"


def test_access_group_follows_the_directory(run):
    run.set_env(ACCESS_GROUP="readers")
    run.go()
    run.groups["readers"]["members"] = ["carol"]
    run.go()
    assert run.dex_filter() == "(&(objectClass=posixAccount)(|(uid=carol)))"
    assert run.file("dex/access-clause") == "readers\n(|(uid=carol))\n"


def test_access_group_on_ad(run):
    run.schema = "ad"
    run.users = ["alice", "bob"]
    run.groups = {"readers": {"members": ["alice"], "groups": ["sub"]}, "sub": {"members": ["bob"]}}
    run.set_env(ACCESS_GROUP="readers")
    run.go()
    assert run.dex_filter() == ("(&(&(objectClass=user)(objectCategory=person))"
                                "(|(sAMAccountName=alice)(sAMAccountName=bob)))")
    assert run.settings[0]["allowed"] == ["alice", "bob"]


def test_hidden_users_are_not_allowed(run):
    run.hidden_clause = "(!(|(uid=carol)))"
    run.go()
    assert run.dex_filter() == "(&(objectClass=posixAccount)(!(|(uid=carol))))"
    assert run.settings[0]["allowed"] == ["alice", "bob"]


# Admin group


def test_admin_group_gives_the_admins_and_the_default_user(run):
    run.groups["admins"]["members"] = ["bob", "alice"]
    run.set_env(ADMIN_GROUP="admins")
    run.go()
    assert run.settings[0]["admins"] == ["alice", "bob"]
    assert run.settings[0]["default_user"] == "alice"
    assert run.file("freshrss/admins") == "alice\nbob\n"


def test_admin_group_missing_keeps_the_admins(run):
    run.set_env(ADMIN_GROUP="admins")
    run.go()
    del run.groups["admins"]
    run.go()
    assert run.settings[0]["admins"] is None
    assert run.file("freshrss/admins") == "alice\n"
    assert run.settings[0]["default_user"] == "alice"


def test_admin_group_missing_keeps_the_first_saved_admin_as_default(run):
    (run.root / "freshrss").mkdir()
    (run.root / "freshrss/admins").write_text("bob\nalice\n")
    run.set_env(ADMIN_GROUP="typo")
    run.go()
    assert run.settings[0]["admins"] is None
    assert run.settings[0]["default_user"] == "bob"
    assert run.file("freshrss/admins") == "bob\nalice\n"


def test_admin_group_missing_without_saved_admins_gives_the_placeholder(run):
    run.set_env(ADMIN_GROUP="typo")
    run.go()
    assert run.settings[0]["admins"] is None
    assert run.settings[0]["default_user"] == "_ns8_no_admin"
    assert not (run.root / "freshrss/admins").exists()


def test_admin_group_empty_removes_the_admins(run):
    run.set_env(ADMIN_GROUP="admins")
    run.go()
    run.groups["admins"]["members"] = []
    run.go()
    assert run.settings[0]["admins"] == []
    assert run.settings[0]["default_user"] == "_ns8_no_admin"
    assert run.file("freshrss/admins") == ""


def test_no_admin_group_gives_no_admin(run):
    run.set_env(ADMIN_GROUP="admins")
    run.go()
    run.unset_env("ADMIN_GROUP")
    run.go()
    assert run.settings[0]["admins"] == []
    assert run.settings[0]["default_user"] == "_ns8_no_admin"
    assert run.file("freshrss/admins") == ""


def test_empty_admin_group_name_gives_no_admin(run):
    run.set_env(ADMIN_GROUP="")
    run.go()
    assert run.settings[0]["admins"] == []


# Domain removed


def test_removed_domain_denies_all_in_the_dex_filter(run, capsys):
    run.set_env(ACCESS_GROUP="readers")
    run.go()
    before = run.dex()
    run.domain_exists = False
    run.go()
    after = run.dex()
    assert DENY_ALL in run.dex_filter()
    # The old port may serve something else now: Dex must not send the bind password there
    assert after["connectors"][0]["config"]["host"] == "cluster-localnode:1"
    # The rest of the file stays as it was
    assert after.pop("connectors") != before.pop("connectors")
    assert after == before
    assert "not found, sign-in is disabled" in capsys.readouterr().err
    assert run.helper_calls()[0] == RESTART


def test_removed_domain_disables_every_account(run):
    run.go()
    run.domain_exists = False
    run.go()
    assert run.settings[0]["allowed"] == []
    assert run.settings[0]["admins"] is None


def test_removed_domain_keeps_the_admins(run):
    run.set_env(ADMIN_GROUP="admins")
    run.go()
    run.domain_exists = False
    run.go()
    assert run.file("freshrss/admins") == "alice\n"
    assert run.settings[0]["default_user"] == "alice"


def test_removed_domain_keeps_the_bind_password_for_dex(run):
    run.go()
    run.domain_exists = False
    run.go()
    assert run.file("secrets/dex.env") == "DEX_CLIENT_SECRET=oidc-secret\nDEX_LDAP_BINDPW=svc-password\n"


def test_removed_domain_second_run_restarts_nothing(run):
    run.go()
    run.domain_exists = False
    run.go()
    run.go()
    assert run.helper_calls() == []


def test_restored_without_its_domain(run):
    run.domain_exists = False
    run.go()
    # Dex needs a complete file to start
    assert run.dex()["issuer"] == "https://rss.example.org/dex"
    assert run.dex()["connectors"][0]["name"] == "example.org"
    assert DENY_ALL in run.dex_filter()
    assert run.file("secrets/dex.env") == "DEX_CLIENT_SECRET=oidc-secret\nDEX_LDAP_BINDPW=\n"
    assert run.settings[0]["allowed"] == []


def test_domain_that_comes_back_opens_the_access_again(run):
    run.go()
    before = run.dex()
    run.domain_exists = False
    run.go()
    run.domain_exists = True
    run.go()
    assert run.dex() == before
    assert run.settings[0]["allowed"] == ["alice", "bob", "carol"]


def test_removed_domain_makes_no_directory_connection(run):
    run.domain_exists = False
    run.go()
    assert not [c for c in run.calls if c[0] == "connect"]


# Run order


def test_no_app_writes_the_files_and_stops(run):
    run.go("--no-app")
    assert run.file("secrets/freshrss.env").startswith("LISTEN=")
    assert (run.root / "dex/config.yaml").exists()
    assert [c for c in run.calls if c[0] not in ("get_domain", "connect", "flock")] == []
    assert not (run.root / "freshrss/admins").exists()


def test_restarts_the_pod_then_applies_the_settings(run):
    run.go()
    assert run.helper_calls() == [RESTART]
    steps = [c[0] for c in run.calls if c[0] in ("helper", "is-active", "wait")]
    assert steps == ["helper", "is-active", "wait"]
    assert ("wait", "20005") in run.calls
    assert len(run.settings) == 1


def test_stopped_freshrss_gets_no_settings(run, capsys):
    run.app_active = False
    run.go()
    assert not [c for c in run.calls if c[0] == "wait"]
    assert run.settings == []
    # The files are written and the restart is a try-restart: the stop stays
    assert run.helper_calls() == [RESTART]
    assert "settings are applied at its next start" in capsys.readouterr().err


def test_freshrss_not_ready_fails_without_settings(run):
    run.app_ready = False
    with pytest.raises(SystemExit) as stop:
        run.go()
    assert stop.value.code == 2
    assert run.settings == []


def test_settings_of_a_default_run(run):
    run.go()
    assert run.settings == [{
        "base_url": "https://rss.example.org", "api_enabled": True, "default_user": "_ns8_no_admin",
        "smtp": None, "admins": [], "allowed": ["alice", "bob", "carol"]}]


@pytest.mark.parametrize("value,expected", [("yes", True), ("no", False), ("", False)])
def test_api_switch(run, value, expected):
    run.set_env(FRESHRSS_API_ENABLED=value)
    run.go()
    assert run.settings[0]["api_enabled"] is expected


def test_the_lock_is_taken_before_anything_is_written(run):
    run.go()
    lock, = [c for c in run.calls if c[0] == "flock"]
    assert lock[1] == fcntl.LOCK_EX
    # Only the lock file exists: the shared temporary files come after it
    assert lock[2] == ["freshrss-apply-config.lock", "secrets"]
    assert run.calls.index(lock) < run.calls.index(("get_domain", "example.org"))

