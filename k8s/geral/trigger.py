"""Every 10 minutes: asks the Geral which team editions are due and dispatches the workflow for each,
once (kept in the state file, on the data volume). Port of main's ansible/roles/geral_trigger."""

import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

STATE = Path(os.environ.get("STATE_FILE", "/data/geral-trigger-dispatched"))
URL = os.environ.get(
    "DISPATCH_URL", "https://api.github.com/repos/dpontejs/geral/actions/workflows/newsletter.yml/dispatches"
)

# One "slug<TAB>kind<TAB>YYYY-MM-DD<TAB>label[<TAB>stage]" per due team; logs go to stderr.
due = subprocess.run([sys.executable, "-m", "geral", "due", "--all"], check=True, stdout=subprocess.PIPE, text=True).stdout
failed = False
STATE.touch()
for line in filter(None, due.splitlines()):
    team, kind, day, label, *stage = line.split("\t")
    key = "|".join([team, label, *filter(None, stage)])
    if key in STATE.read_text().splitlines():
        print("already dispatched:", key)
        continue
    inputs = {"team": team, "edition": kind, "date": day, "dry_run": "false", "skip_if_sent": "true"}
    if any(stage):
        inputs["stage"] = stage[0]
    request = urllib.request.Request(
        URL,
        data=json.dumps({"ref": "main", "inputs": inputs}).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        urllib.request.urlopen(request, timeout=30)
    except OSError as error:
        print("dispatch failed, retrying next tick:", key, error, file=sys.stderr)
        failed = True
    else:
        with STATE.open("a") as f:
            f.write(key + "\n")
        print("dispatched:", key)
sys.exit(failed)
