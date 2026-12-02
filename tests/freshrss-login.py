#!/usr/bin/env python3
#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Sign in to FreshRSS through Dex like a browser, on the node.
# Print "admin", "user" or "refused".
#
import re
import ssl
import sys
import http.cookiejar
import urllib.request
from urllib.parse import urljoin

base, user, password = sys.argv[1], sys.argv[2], sys.argv[3]
host = base.split("://", 1)[1].split("/")[0]
resolve = sys.argv[4] if len(sys.argv) > 4 else None

if resolve:
    # Like curl --resolve: Traefik answers on the node, nothing resolves the name
    import socket
    real = socket.getaddrinfo
    socket.getaddrinfo = lambda h, *a, **k: real(resolve if h == host else h, *a, **k)

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
opener = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
    urllib.request.HTTPSHandler(context=ctx))
# mod_auth_openidc answers 401 instead of redirecting a client that does not accept HTML
opener.addheaders = [("Accept", "text/html")]


def fetch(url, data=None):
    try:
        with opener.open(url, data=data, timeout=30) as r:
            return r.status, r.geturl(), r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.geturl(), e.read().decode(errors="replace")


status, url, page = fetch(base + "/i/")
form = re.search(r'<form[^>]*action="([^"]+)"', page)
if "/dex/" not in url or not form:
    sys.exit(f"no Dex login form at {url} ({status})")
action = urljoin(url, form.group(1).replace("&amp;", "&"))
data = urllib.parse.urlencode({"login": user, "password": password}).encode()
status, url, page = fetch(action, data)
if not url.startswith(base + "/i/") or status != 200 or user not in page:
    print("refused")
elif "a=manage" in page:
    print("admin")
else:
    print("user")
