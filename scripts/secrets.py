#!/usr/bin/env python3
"""Creates the apps' Secrets in the cluster from ~/.config/infra/secrets.env, without printing them.

Which secret goes to which variable comes from main's Ansible templates, the same the VPS uses.
Usage: bash -c 'set -a; . ~/.config/infra/secrets.env; scripts/secrets.py | ssh ubuntu@<node> kubectl apply -f -'
"""

import json
import os
import re
import subprocess

LOOKUP = re.compile(r"^(\w+)='?\{\{ lookup\('env', '(\w+)'\) \}\}'?$", re.M)


def secret(name: str, data: dict[str, str]) -> dict:
    empty = [k for k, v in data.items() if not v]
    assert not empty, f"{name}: missing {empty}"
    return {"apiVersion": "v1", "kind": "Secret", "metadata": {"name": name, "namespace": "dponte"}, "stringData": data}


items = []
for app in ("geral", "hachibu", "mandacaru", "today"):
    template = subprocess.run(
        ["git", "show", f"origin/main:ansible/roles/stacks/templates/{app}.env.j2"],
        check=True, capture_output=True, text=True,
    ).stdout
    items.append(secret(f"{app}-env", {name: os.environ.get(var, "") for name, var in LOOKUP.findall(template)}))

env = os.environ
items.append(secret("geral-trigger-env", {"GITHUB_TOKEN": env.get("GERAL_GITHUB_TOKEN", "")}))
items.append(secret("backup-env", {
    "RESTIC_REPOSITORY": "rclone:gdrive:cluster-backup",
    "RESTIC_PASSWORD": env.get("BACKUP_CLUSTER_RESTIC_PASSWORD", ""),
    "RCLONE_CONFIG_GDRIVE_TYPE": "drive",
    "RCLONE_CONFIG_GDRIVE_SCOPE": "drive.file",
    "RCLONE_CONFIG_GDRIVE_CLIENT_ID": env.get("BACKUP_DRIVE_CLIENT_ID", ""),
    "RCLONE_CONFIG_GDRIVE_CLIENT_SECRET": env.get("BACKUP_DRIVE_CLIENT_SECRET", ""),
    "RCLONE_CONFIG_GDRIVE_TOKEN": env.get("BACKUP_DRIVE_TOKEN", ""),
}))
items.append(secret("backup-alert-env", {
    "RESEND_API_KEY": env.get("FLAMENGO_NEWS_RESEND_API_KEY", ""),
    "NOTIFY_EMAIL": env.get("FLAMENGO_NEWS_NOTIFY_EMAIL", ""),
    "ALERT_FROM": "Cluster <geral@diegoponte.dev>",
}))
print(json.dumps({"apiVersion": "v1", "kind": "List", "items": items}))
