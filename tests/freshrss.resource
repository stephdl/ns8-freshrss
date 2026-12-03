*** Settings ***
Library    SSHLibrary
Resource    api.resource
Resource    ldap_providers.resource

*** Variables ***
# Nothing resolves this name: the login script runs on the node and sends it
# to Traefik on 127.0.0.1, which serves a self-signed certificate.
${TEST_HOST}    freshrss.ns8-ci.test
${CURL}    curl -s -k --max-time 20 --resolve ${TEST_HOST}:443:127.0.0.1
${SCENARIO}    install
# The update scenario installs the release published in this forge
${FORGE_URL}    https://forge.de-labrusse.fr/ns8/updates/

*** Keywords ***
Configure freshrss
    [Arguments]    ${access_group}=    ${admin_group}=g1    ${api_enabled}=true    ${refresh_minutes}=30
    Run task    module/${module_id}/configure-module
    ...    {"host":"${TEST_HOST}","lets_encrypt":false,"user_domain":"${user_domain}","access_group":"${access_group}","admin_group":"${admin_group}","api_enabled":${api_enabled},"refresh_minutes":${refresh_minutes}}

Get configuration
    ${config} =    Run task    module/${module_id}/get-configuration    {}
    RETURN    ${config}

Containers are running
    ${out} =    Execute Command    runagent -m ${module_id} podman ps --format '{{.Names}} {{.Status}}'
    Should Match Regexp    ${out}    (?m)^freshrss-app Up
    Should Match Regexp    ${out}    (?m)^mariadb-app Up
    Should Match Regexp    ${out}    (?m)^dex-app Up

URL answers
    [Arguments]    ${url}    ${code}=200
    ${out} =    Execute Command    ${CURL} -o /dev/null -w '\%{http_code}' ${url}
    Should Be Equal    ${out}    ${code}

FreshRSS answers
    URL answers    https://${TEST_HOST}/api/
    URL answers    https://${TEST_HOST}/dex/.well-known/openid-configuration

Sign in
    [Documentation]    Sign in through Dex like a browser. Return admin, user or refused.
    [Arguments]    ${user}    ${pass}=${password}
    Put File    ${CURDIR}/freshrss-login.py    /tmp/freshrss-login.py    mode=0700
    ${out} =    Execute Command    python3 /tmp/freshrss-login.py https://${TEST_HOST} ${user} '${pass}' 127.0.0.1
    RETURN    ${out.strip()}

Sign in gives
    [Arguments]    ${user}    ${expected}    ${pass}
    ${out} =    Sign in    ${user}    ${pass}
    Should Be Equal    ${out}    ${expected}

Sign in should give
    [Arguments]    ${user}    ${expected}    ${pass}=${password}
    # PHP keeps a changed configuration file in its cache for 2 seconds
    Wait Until Keyword Succeeds    20 seconds    3 seconds    Sign in gives    ${user}    ${expected}    ${pass}

Apply the groups now
    # The timer refreshes the groups every 5 minutes: do not wait for it
    ${rc} =    Execute Command    runagent -m ${module_id} freshrss-apply-config
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0

FreshRSS users
    ${out} =    Execute Command    runagent -m ${module_id} podman exec -u www-data freshrss-app php cli/list-users.php
    RETURN    ${out}

User email
    [Arguments]    ${user}
    ${out} =    Execute Command    runagent -m ${module_id} podman exec -u www-data freshrss-app php cli/user-info.php --user ${user} --json
    ${info} =    Evaluate    json.loads($out)[0]    modules=json
    RETURN    ${info}[mail_login]

Module environment
    [Arguments]    ${name}
    ${out} =    Execute Command    runagent -m ${module_id} printenv ${name}
    RETURN    ${out.strip()}

OIDC secret checksum
    ${out} =    Execute Command    runagent -m ${module_id} sha256sum secrets/oidc.env
    RETURN    ${out.split()}[0]

Add a feed
    [Documentation]    Store a subscription in the database. Its URL never resolves: nothing is fetched.
    [Arguments]    ${user}    ${name}
    ${opml} =    Set Variable    <?xml version="1.0"?><opml version="2.0"><head><title>robot</title></head><body><outline text="${name}" type="rss" xmlUrl="https://${name}.invalid/feed.xml"/></body></opml>
    ${rc} =    Execute Command
    ...    printf '%s' '${opml}' | runagent -m ${module_id} podman exec -i -u www-data freshrss-app sh -c 'cat > /tmp/robot.opml && php cli/import-for-user.php --user ${user} --filename /tmp/robot.opml'
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0

Feed count
    [Arguments]    ${user}
    ${out} =    Execute Command    runagent -m ${module_id} podman exec -u www-data freshrss-app php cli/user-info.php --user ${user} --json
    ${info} =    Evaluate    json.loads($out)[0]    modules=json
    RETURN    ${info}[feeds]

Volume path
    [Arguments]    ${volume}
    # A volume on an additional disk keeps its data at the device path
    ${device} =    Execute Command    runagent -m ${module_id} podman volume inspect --format '{{index .Options "device"}}' ${volume}
    ${out} =    Execute Command    runagent -m ${module_id} podman volume inspect --format '{{.Mountpoint}}' ${volume}
    IF    $device.strip()
        RETURN    ${device.strip()}
    END
    RETURN    ${out.strip()}

Write marker
    [Arguments]    ${volume}    ${text}
    ${path} =    Volume path    ${volume}
    ${rc} =    Execute Command    runagent -m ${module_id} podman unshare sh -c 'echo ${text} > ${path}/robot-marker'
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0

Read marker
    [Arguments]    ${volume}
    ${path} =    Volume path    ${volume}
    ${out} =    Execute Command    runagent -m ${module_id} podman unshare cat ${path}/robot-marker
    RETURN    ${out}

Run the backup
    Run task    cluster/run-backup    {"id":${backup_id}}
    ${snapshots} =    Run task    cluster/read-backup-snapshots
    ...    {"repository":"${repository}","path":"freshrss/${module_uuid}"}
    Should Not Be Empty    ${snapshots}
    RETURN    ${snapshots}
