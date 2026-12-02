*** Settings ***
Library    SSHLibrary
Resource    freshrss.resource

*** Keywords ***
No route is left
    ${traefik} =    Execute Command    redis-cli get node/1/default_instance/traefik
    ${routes} =    Run task    module/${traefik.strip()}/list-routes    {"expand_list":false}
    Should Not Contain    ${routes}    ${module_id}
    Should Not Contain    ${routes}    ${module_id}-dex

*** Test Cases ***
Check if freshrss is removed correctly
    ${rc} =    Execute Command    remove-module --no-preserve ${module_id}
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0

Check if the routes are removed
    # Traefik drops the routes from its module-removed event, after remove-module returns
    Wait Until Keyword Succeeds    60 seconds    3 seconds    No route is left

Remove the user domain
    Remove LDAP user domain

Remove the forge
    Skip If    '${SCENARIO}' != 'update'    only the update scenario adds it
    Run task    cluster/remove-repository    {"name":"stephdl"}

