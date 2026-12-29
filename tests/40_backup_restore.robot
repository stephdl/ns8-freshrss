*** Settings ***
Library    SSHLibrary
Resource    freshrss.resource

*** Keywords ***
The restore has run
    # Without it the checks below would pass against the old instance
    Should Be True    ${restored}    the restore did not complete

Remove the clone
    [Arguments]    ${id}
    Execute Command    redis-cli hset module/${module_id}/environment TRAEFIK_LETS_ENCRYPT False
    ${rc} =    Execute Command    remove-module --no-preserve ${id}    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0

*** Test Cases ***
Record the instance before the backup
    Configure freshrss    access_group=g1
    Sign in should give    u1    admin
    # The subscriptions live in MariaDB: they prove the dump and its restore
    Add a feed    u1    robot-live
    ${feeds} =    Feed count    u1
    Set Suite Variable    ${feeds_before}    ${feeds}
    Write marker    freshrss-data    robot
    # The README says the Dex sessions are left out of the backup
    Write marker    dex-data    robot
    ${secret} =    OIDC secret checksum
    ${uuid} =    Module environment    MODULE_UUID
    ${node} =    Module environment    NODE_ID
    Set Suite Variable    ${secret_sum}    ${secret}
    Set Suite Variable    ${module_uuid}    ${uuid}
    Set Suite Variable    ${module_node}    ${node}
    Set Suite Variable    ${old_module_id}    ${module_id}
    Set Suite Variable    ${restored}    ${FALSE}

Use the node local backup repository
    # A repository URL must be unique: reuse the node's one if it exists
    ${ip} =    Execute Command    redis-cli hget node/${module_node}/vpn ip_address
    ${url} =    Set Variable    webdav:http://${ip.strip()}:4694
    ${repos} =    Run task    cluster/list-backup-repositories    {}
    ${found} =    Evaluate    [r['id'] for r in $repos['repositories'] if r['url'] == $url]
    IF    ${found}
        Set Suite Variable    ${repository}    ${found}[0]
        Set Suite Variable    ${repository_created}    ${FALSE}
    ELSE
        ${out} =    Run task    cluster/add-backup-repository
        ...    {"provider":"cluster","name":"freshrss-test","url":"${url}","password":"","parameters":{}}
        Set Suite Variable    ${repository}    ${out}[id]
        Set Suite Variable    ${repository_created}    ${TRUE}
    END

Back up freshrss while it is stopped
    # run-backup skips a disabled backup, so enable it on a far schedule
    ${bid} =    Run task    cluster/add-backup
    ...    {"name":"freshrss-test","instances":["${module_id}"],"repository":"${repository}","schedule":"*-12-31 03:17:00","retention":2,"enabled":true}
    Set Suite Variable    ${backup_id}    ${bid}
    # A private MariaDB server dumps the volume when the module is stopped
    Execute Command    runagent -m ${module_id} systemctl --user stop freshrss.service
    ${snapshots} =    Run the backup
    Set Suite Variable    ${stopped_snapshot}    ${snapshots}[-1][id]
    ${rc} =    Execute Command    runagent -m ${module_id} systemctl --user start freshrss.service mariadb-app.service dex-app.service freshrss-app.service
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0
    Wait Until Keyword Succeeds    180 seconds    5 seconds    FreshRSS answers

Back up freshrss while it runs
    ${snapshots} =    Run the backup
    Set Suite Variable    ${snapshot}    ${snapshots}[-1][id]
    Should Not Be Equal    ${snapshot}    ${stopped_snapshot}
    # Changed after the backup: the restore must bring back the old state
    Add a feed    u1    robot-after-backup

Restore freshrss in place
    ${out} =    Run task    cluster/restore-module
    ...    {"repository":"${repository}","path":"freshrss/${module_uuid}","snapshot":"${snapshot}","node":${module_node},"replace":true}
    Should Be Equal    ${out}[module_uuid]    ${module_uuid}
    Should Not Be Equal    ${out}[module_id]    ${old_module_id}
    Set Global Variable    ${module_id}    ${out}[module_id]
    Set Suite Variable    ${restored}    ${TRUE}
    ${rc} =    Execute Command    runagent -m ${old_module_id} true
    ...    return_rc=True    return_stdout=False
    Should Not Be Equal As Integers    ${rc}    0    ${old_module_id} must be gone after a replace

Check if the settings survive the restore
    [Setup]    The restore has run
    ${config} =    Get configuration
    Should Be Equal    ${config}[host]    ${TEST_HOST}
    Should Be Equal    ${config}[access_group]    g1
    Should Be Equal    ${config}[admin_group]    g1
    Should Be True    ${config}[has_route]

Check if the users and the OIDC secret survive the restore
    [Setup]    The restore has run
    ${secret} =    OIDC secret checksum
    Should Be Equal    ${secret}    ${secret_sum}
    Wait Until Keyword Succeeds    120 seconds    5 seconds    Containers are running
    Wait Until Keyword Succeeds    180 seconds    5 seconds    FreshRSS answers
    ${users} =    FreshRSS users
    Should Contain    ${users}    u1
    Should Contain    ${users}    u2
    ${feeds} =    Feed count    u1
    Should Be Equal As Integers    ${feeds}    ${feeds_before}
    ${out} =    Read marker    freshrss-data
    Should Be Equal    ${out}    robot

Check if the Dex sessions are left out of the backup
    [Setup]    The restore has run
    ${out} =    Read marker    dex-data
    Should Not Contain    ${out}    robot

Check if the restored instance signs in
    [Setup]    The restore has run
    Sign in should give    u1    admin
    Sign in should give    u2    refused

Restore the snapshot taken while freshrss was stopped
    [Setup]    The restore has run
    ${previous} =    Set Variable    ${module_id}
    ${out} =    Run task    cluster/restore-module
    ...    {"repository":"${repository}","path":"freshrss/${module_uuid}","snapshot":"${stopped_snapshot}","node":${module_node},"replace":true}
    Set Global Variable    ${module_id}    ${out}[module_id]
    Wait Until Keyword Succeeds    120 seconds    5 seconds    Containers are running
    Wait Until Keyword Succeeds    180 seconds    5 seconds    FreshRSS answers
    ${feeds} =    Feed count    u1
    Should Be Equal As Integers    ${feeds}    ${feeds_before}
    Sign in should give    u1    admin

Check a clone is an identical copy without Let's Encrypt
    [Setup]    The restore has run
    # Only the flag: a real certificate needs a public name
    Execute Command    redis-cli hset module/${module_id}/environment TRAEFIK_LETS_ENCRYPT True
    ${source} =    Get configuration
    ${clone} =    Run task    cluster/clone-module    {"module":"${module_id}","node":${module_node},"replace":false}
    ${config} =    Run task    module/${clone}[module_id]/get-configuration    {}
    Should Be True    ${config}[has_route]
    FOR    ${key}    IN    host    user_domain    access_group    admin_group    api_enabled    refresh_minutes
        Should Be Equal    ${config}[${key}]    ${source}[${key}]    ${key}
    END
    ${flag} =    Execute Command    redis-cli hget module/${clone}[module_id]/environment TRAEFIK_LETS_ENCRYPT
    Should Be Equal    ${flag}    False
    FOR    ${id}    IN    ${module_id}    ${clone}[module_id]
        ${rc} =    Execute Command    runagent -m ${id} systemctl --user is-active freshrss-app.service dex-app.service mariadb-app.service
        ...    return_rc=True    return_stdout=False
        Should Be Equal As Integers    ${rc}    0    ${id} must run
    END
    [Teardown]    Remove the clone    ${clone}[module_id]

Remove the test backup
    Run task    cluster/remove-backup    {"id":${backup_id}}
    IF    ${repository_created}
        Run task    cluster/remove-backup-repository    {"id":"${repository}"}
    END
