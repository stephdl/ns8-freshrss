*** Settings ***
Library    SSHLibrary
Resource    freshrss.resource

*** Keywords ***
Enable the forge
    # The module is published there, not in the default NS8 repositories
    ${rc} =    Execute Command
    ...    api-cli run add-repository --data '{"name":"stephdl","url":"${FORGE_URL}","status":true}'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0

*** Test Cases ***
Create the user domain
    Configure LDAP user domain

Check if freshrss is installed correctly
    # The update scenario starts from the release published in the forge,
    # and moves it to the image under test once it holds data
    IF    '${SCENARIO}' == 'update'
        Enable the forge
        ${image} =    Set Variable    freshrss
    ELSE
        ${image} =    Set Variable    ${IMAGE_URL}
    END
    ${output}  ${rc} =    Execute Command    add-module ${image} 1
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}  0
    &{output} =    Evaluate    ${output}
    Set Global Variable    ${module_id}    ${output.module_id}

Check if an unconfigured instance reads back empty
    Skip If    '${SCENARIO}' == 'update'    the install scenario covers a fresh instance
    ${config} =    Get configuration
    Should Be Equal    ${config}[host]    ${EMPTY}
    Should Not Be True    ${config}[has_route]

Check if freshrss refuses an unknown user domain
    Skip If    '${SCENARIO}' == 'update'    the install scenario covers a fresh instance
    Task should fail validation    module/${module_id}/configure-module
    ...    {"host":"${TEST_HOST}","lets_encrypt":false,"user_domain":"missing.ns8-ci.test","access_group":"","admin_group":"","api_enabled":true,"refresh_minutes":30}
    ...    user_domain_not_found

Check if freshrss refuses an unknown refresh interval
    Skip If    '${SCENARIO}' == 'update'    the install scenario covers a fresh instance
    Task should fail validation    module/${module_id}/configure-module
    ...    {"host":"${TEST_HOST}","lets_encrypt":false,"user_domain":"${user_domain}","access_group":"","admin_group":"","api_enabled":true,"refresh_minutes":7}
    ...    refresh_minutes

Check if freshrss can be configured
    Configure freshrss
    ${config} =    Get configuration
    Should Be Equal    ${config}[host]    ${TEST_HOST}
    Should Be Equal    ${config}[user_domain]    ${user_domain}
    Should Be Equal    ${config}[admin_group]    g1
    Should Be Equal As Integers    ${config}[refresh_minutes]    30
    Should Not Be True    ${config}[lets_encrypt]
    Should Be True    ${config}[has_route]

Check if the services are running
    Wait Until Keyword Succeeds    120 seconds    5 seconds    Containers are running
    Wait Until Keyword Succeeds    180 seconds    5 seconds    FreshRSS answers

Save data before the update
    # The first sign-in creates the FreshRSS account, the feed lives in MariaDB
    Sign in should give    u1    admin
    Add a feed    u1    robot-before-update
    ${feeds} =    Feed count    u1
    Set Suite Variable    ${feeds_before_update}    ${feeds}
    Write marker    freshrss-data    before-update
    ${secret} =    OIDC secret checksum
    Set Suite Variable    ${secret_before_update}    ${secret}
    ${config} =    Get configuration
    Set Suite Variable    ${config_before_update}    ${config}

Update freshrss to the image under test
    Skip If    '${SCENARIO}' != 'update'    scenario is ${SCENARIO}, nothing to update
    ${rc} =    Execute Command
    ...    api-cli run update-module --data '{"force":true,"module_url":"${IMAGE_URL}","instances":["${module_id}"]}'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0
    ${image} =    Module environment    IMAGE_URL
    Should Be Equal    ${image}    ${IMAGE_URL}

Check if the settings survive the update
    Skip If    '${SCENARIO}' != 'update'    scenario is ${SCENARIO}, nothing to update
    ${config} =    Get configuration
    # Only the keys the release had: a new release may add settings
    ${changed} =    Evaluate    [k for k, old, new in zip($config_before_update.keys(), $config_before_update.values(), map($config.get, $config_before_update)) if old != new]
    Should Be Empty    ${changed}

Check if the feeds and the OIDC secret survive the update
    # Right after the writes in the install scenario, after the update in the other one
    Wait Until Keyword Succeeds    120 seconds    5 seconds    Containers are running
    Wait Until Keyword Succeeds    180 seconds    5 seconds    FreshRSS answers
    ${feeds} =    Feed count    u1
    Should Be Equal As Integers    ${feeds}    ${feeds_before_update}
    ${out} =    Read marker    freshrss-data
    Should Be Equal    ${out}    before-update
    ${secret} =    OIDC secret checksum
    Should Be Equal    ${secret}    ${secret_before_update}

Check if the user signs in after the update
    Sign in should give    u1    admin
