#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import os
import agent


def configure(env):
    """Configure a clone, a moved or a restored instance with the settings of its source."""
    # A never configured instance stays so: no service starts and no route is added
    if not env.get("TRAEFIK_HOST"):
        return
    result = agent.tasks.run(agent_id=os.environ["AGENT_ID"], action="configure-module", data={
        "host": env["TRAEFIK_HOST"],
        # The DNS may still point to the old node: a refused certificate would fail the whole action
        "lets_encrypt": False,
        "user_domain": env.get("USER_DOMAIN", ""),
        "access_group": env.get("ACCESS_GROUP", ""),
        "admin_group": env.get("ADMIN_GROUP", ""),
        "api_enabled": env.get("FRESHRSS_API_ENABLED", "yes") == "yes",
        "refresh_minutes": int(env.get("FRESHRSS_REFRESH_MINUTES") or 30),
    })
    agent.assert_exp(result["exit_code"] == 0, "The configure-module subtask failed!")
