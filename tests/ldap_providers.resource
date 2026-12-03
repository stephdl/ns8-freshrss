*** Settings ***
Resource    api.resource

*** Variables ***
${user_domain}    ldap.dom.test
${password}    Nethesis,1234

*** Keywords ***
Configure LDAP user domain
    ${response} =    Run task    cluster/add-internal-provider    {"image":"openldap","node":1}
    Set Global Variable    ${mid_ldap}    ${response['module_id']}
    Run task    module/${mid_ldap}/configure-module
    ...    {"domain":"${user_domain}","admuser":"admin","admpass":"${password}","provision":"new-domain"}
    # u1 is in the access group, u2 is not. Dex needs displayName.
    Run task    module/${mid_ldap}/add-user    {"user":"u1","display_name":"First User","mail":"first.user@${user_domain}","password":"${password}"}
    Run task    module/${mid_ldap}/add-user    {"user":"u2","display_name":"Second User","password":"${password}"}
    Run task    module/${mid_ldap}/add-group    {"group":"g1","description":"Group One","users":["u1"]}

Remove LDAP user domain
    Run task    cluster/remove-internal-domain    {"domain":"${user_domain}"}
