*** Settings ***
Library    SSHLibrary
Resource    freshrss.resource

*** Keywords ***
The restore has run
    # Without it the checks below would pass against the old instance
    Should Be True    ${restored}    the restore did not complete

*** Test Cases ***
Record the instance before the backup
    Configure freshrss    access_group=g1
    Sign in should give    u1    admin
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

Back up freshrss
    # run-backup skips a disabled backup, so enable it on a far schedule
    ${bid} =    Run task    cluster/add-backup
    ...    {"name":"freshrss-test","instances":["${module_id}"],"repository":"${repository}","schedule":"*-12-31 03:17:00","retention":1,"enabled":true}
    Set Suite Variable    ${backup_id}    ${bid}
    Run task    cluster/run-backup    {"id":${backup_id}}
    ${snapshots} =    Run task    cluster/read-backup-snapshots
    ...    {"repository":"${repository}","path":"freshrss/${module_uuid}"}
    Should Not Be Empty    ${snapshots}
    Set Suite Variable    ${snapshot}    ${snapshots}[-1][id]

Restore freshrss in place
    ${out} =    Run task    cluster/restore-module
    ...    {"repository":"${repository}","path":"freshrss/${module_uuid}","snapshot":"${snapshot}","node":${module_node},"replace":true}
    Should Be Equal    ${out}[module_uuid]    ${module_uuid}
    Set Global Variable    ${module_id}    ${out}[module_id]
    Set Suite Variable    ${restored}    ${TRUE}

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

Check if the restored instance signs in
    [Setup]    The restore has run
    Sign in should give    u1    admin
    Sign in should give    u2    refused

Remove the test backup
    Run task    cluster/remove-backup    {"id":${backup_id}}
    IF    ${repository_created}
        Run task    cluster/remove-backup-repository    {"id":"${repository}"}
    END
