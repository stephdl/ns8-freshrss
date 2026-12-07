*** Settings ***
Library    SSHLibrary
Resource    freshrss.resource

*** Variables ***
${CLUSTER_USER}      admin
${CLUSTER_PASSWORD}  Nethesis,1234
${SCREENSHOTS}       ${OUTPUT DIR}/browser/screenshot

*** Keywords ***
Login to cluster-admin
    New Page    https://${NODE_ADDR}/cluster-admin/
    Fill Text    text="Username"    ${CLUSTER_USER}
    Click    button >> text="Continue"
    Fill Text    text="Password"    ${CLUSTER_PASSWORD}
    Click    button >> text="Log in"
    Wait For Elements State    css=#main-content    visible    timeout=10s

Open the module page
    [Arguments]    ${page}    ${title}
    Go To    https://${NODE_ADDR}/cluster-admin/#/apps/${module_id}?page=${page}
    Wait For Elements State    iframe >>> h2 >> text="${title}"    visible    timeout=20s
    # The page reads its data through a task: let it fill before the shot
    Sleep    5s

*** Test Cases ***
Check the pages of the module and take screenshots
    [Tags]    ui
    Import Library    Browser
    New Browser    chromium    headless=True
    New Context    ignoreHTTPSErrors=True    viewport={'width': 1440, 'height': 900}
    Login to cluster-admin
    Open the module page    status    Status
    Take Screenshot    filename=${SCREENSHOTS}/1._Status.png
    Open the module page    settings    Settings
    # The settings are taller than the screen
    Take Screenshot    filename=${SCREENSHOTS}/2._Settings.png    fullPage=True
    Open the module page    about    About
    Take Screenshot    filename=${SCREENSHOTS}/3._About.png
    Close Browser
