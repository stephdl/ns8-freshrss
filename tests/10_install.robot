*** Settings ***
Library    SSHLibrary
Resource    freshrss.resource

*** Test Cases ***
Create the user domain
    Configure LDAP user domain

Check if freshrss is installed correctly
    ${output}  ${rc} =    Execute Command    add-module ${IMAGE_URL} 1
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}  0
    &{output} =    Evaluate    ${output}
    Set Global Variable    ${module_id}    ${output.module_id}

Check if an unconfigured instance reads back empty
    ${config} =    Get configuration
    Should Be Equal    ${config}[host]    ${EMPTY}
    Should Not Be True    ${config}[has_route]

Check if freshrss refuses an unknown user domain
    Task should fail validation    module/${module_id}/configure-module
    ...    {"host":"${TEST_HOST}","lets_encrypt":false,"user_domain":"missing.ns8-ci.test","access_group":"","admin_group":"","api_enabled":true,"refresh_minutes":30}
    ...    user_domain_not_found

Check if freshrss refuses an unknown refresh interval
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
