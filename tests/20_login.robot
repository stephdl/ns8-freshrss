*** Settings ***
Library    SSHLibrary
Resource    freshrss.resource

*** Keywords ***
API login is refused
    ${out} =    Execute Command    ${CURL} -o /dev/null -w '\%{http_code}' --data-urlencode Email=u2 --data-urlencode Passwd=Robot-Api-1 https://${TEST_HOST}/api/greader.php/accounts/ClientLogin
    Should Not Be Equal    ${out}    200

*** Test Cases ***
Check if a member of the admin group signs in as admin
    Sign in should give    u1    admin

Check if another domain user signs in without admin rights
    Sign in should give    u2    user
    ${users} =    FreshRSS users
    Should Contain    ${users}    u2

Check if the directory email reaches FreshRSS
    Apply the groups now
    ${email} =    User email    u1
    Should Be Equal    ${email}    first.user@${user_domain}
    ${email} =    User email    u2
    Should Be Empty    ${email}

Check if a wrong password is refused
    Sign in should give    u1    refused    pass=wrong-password

Check if a client cannot claim a user with a header
    ${out} =    Execute Command    ${CURL} -o /dev/null -w '\%{http_code}' -H 'Remote-User: u1' -H 'X-WebAuth-User: u1' -H 'Accept: text/html' https://${TEST_HOST}/i/
    Should Be Equal    ${out}    302

Check if the access group keeps other users out
    Configure freshrss    access_group=g1
    Sign in should give    u1    admin
    Sign in should give    u2    refused

Check if a missing access group keeps everybody out
    Configure freshrss    access_group=no-such-group
    Sign in should give    u1    refused

Check if admin rights follow the admin group
    Configure freshrss    admin_group=
    Sign in should give    u1    user
    Configure freshrss
    Sign in should give    u1    admin

Check if the mobile API takes an API password
    ${rc} =    Execute Command    runagent -m ${module_id} podman exec -u www-data freshrss-app php cli/update-user.php --user u2 --api-password Robot-Api-1
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0
    ${out} =    Execute Command    ${CURL} --data-urlencode Email=u2 --data-urlencode Passwd=Robot-Api-1 https://${TEST_HOST}/api/greader.php/accounts/ClientLogin
    Should Contain    ${out}    Auth=u2/

Check if the mobile API can be turned off
    Configure freshrss    api_enabled=false
    # PHP keeps a changed configuration file in its cache for 2 seconds
    Wait Until Keyword Succeeds    20 seconds    3 seconds    API login is refused
    Configure freshrss

Check if the refresh interval reaches the cron job
    Configure freshrss    refresh_minutes=15
    ${out} =    Execute Command    runagent -m ${module_id} podman exec freshrss-app crontab -l
    Should Contain    ${out}    */15
    Configure freshrss
