"""E-mails the owner when the newest snapshot is too old, missing or unreadable. Reads restic's JSON."""

import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

LIMIT = timedelta(hours=float(os.environ.get("MAX_AGE_HOURS", "26")))


def problem(text: str, now: datetime) -> str | None:
    try:
        times = [s["time"] for s in json.loads(text)]
    except (ValueError, TypeError, KeyError):
        return "could not read the backups on Google Drive"
    if not times:
        return "there is no backup on Google Drive"
    # restic writes nanoseconds, which fromisoformat rejects.
    newest = max(datetime.fromisoformat(re.sub(r"(\.\d{6})\d+", r"\1", t)) for t in times)
    return f"last backup: {newest:%d/%m/%Y %H:%M} UTC" if now - newest > LIMIT else None


if __name__ == "__main__":
    path = Path("/work/snapshots.json")
    found = problem(path.read_text() if path.exists() else "", datetime.now(timezone.utc))
    print(found or "recent backup found")
    if found:
        request = urllib.request.Request(
            "https://api.resend.com/emails",
            data=json.dumps({
                "from": os.environ["ALERT_FROM"],
                "to": [os.environ["NOTIFY_EMAIL"]],
                "subject": "Backup do cluster atrasado",
                "text": f"{found}\n\nVer: kubectl -n dponte get jobs; kubectl -n dponte logs job/<backup-...> -c restic",
            }).encode(),
            # Resend's CDN refuses Python's default User-Agent.
            headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}", "Content-Type": "application/json", "User-Agent": "infra-backup-check"},
        )
        print("e-mail sent:", urllib.request.urlopen(request, timeout=30).status)
    sys.exit(bool(found))
