"""vps-backup with fake `docker` and `restic` on PATH: what gets staged and what counts as failure."""

import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "ansible/roles/backup/files/vps-backup"


class VpsBackupTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for name in ("bin", "state", "seen"):
            (self.dir / name).mkdir()
        app, mongo = (self.dir / "volumes" / v / "_data" for v in ("app_data", "mongo"))
        app.mkdir(parents=True)
        mongo.mkdir(parents=True)
        (app / "photo.jpg").write_bytes(b"jpg")
        (mongo / "WiredTiger").write_text("wt")
        # An open connection keeps the last row only in the -wal file.
        self.db = sqlite3.connect(app / "app.db")
        self.addCleanup(self.db.close)
        self.db.execute("pragma journal_mode=wal")
        self.db.execute("create table t (x)")
        self.db.execute("insert into t values (42)")
        self.db.commit()

        pushes = self.pushes = []

        class Kuma(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                pushes.append(self.path)
                self.send_response(200)
                self.end_headers()

            def log_message(self, *args: object) -> None:
                pass

        # The script calls port 3001 of the IP `docker inspect` answers; a free loopback IP avoids clashes.
        self.kuma = HTTPServer(("127.0.0.77", 3001), Kuma)
        self.addCleanup(self.kuma.server_close)
        self.addCleanup(self.kuma.shutdown)
        threading.Thread(target=self.kuma.serve_forever, daemon=True).start()

    def run_backup(self, mongo_running: bool = False, restic_fails: str = "none") -> subprocess.CompletedProcess:
        self.fake("docker", f'[ "$1" = inspect ] && echo 127.0.0.77 || echo "{"abc" if mongo_running else ""}"')
        self.fake("restic", f'echo "$1" >> "{self.dir}/restic.log"; [ "$1" = {restic_fails} ] && exit 1; '
                            f'[ "$1" = backup ] && cp -r "$3" "{self.dir}/seen/"; exit 0')
        env = {
            "PATH": f"{self.dir / 'bin'}:{os.environ['PATH']}",
            "DOCKER_VOLUMES_DIR": str(self.dir / "volumes"),
            "STATE_DIRECTORY": str(self.dir / "state"),
            "LIVE_VOLUMES": "app_data",
            "OFFLINE_VOLUMES": "mongo",
            "STACKS_DIR": "/opt/stacks",
            "KUMA_CONTAINER": "kuma",
            "PUSH_TOKEN": "tok",
        }
        return subprocess.run([sys.executable, str(SCRIPT)], env=env, capture_output=True, text=True)

    def fake(self, name: str, body: str) -> None:
        path = self.dir / "bin" / name
        path.write_text(f"#!/usr/bin/env bash\n{body}\n")
        path.chmod(0o755)

    def test_backs_up_everything_and_pushes_up(self) -> None:
        result = self.run_backup()
        self.assertEqual(result.returncode, 0, result.stderr)
        staged = self.dir / "seen/staging"
        self.assertEqual(sorted(p.name for p in (staged / "app_data").iterdir()), ["app.db", "photo.jpg"])
        copy = sqlite3.connect(staged / "app_data/app.db")
        self.addCleanup(copy.close)
        self.assertEqual(copy.execute("select x from t").fetchall(), [(42,)])
        self.assertTrue((staged / "mongo/WiredTiger").exists())
        self.assertEqual(self.pushes, ["/api/push/tok?status=up&msg=OK"])
        self.assertFalse((self.dir / "state/staging").exists(), "plain copies must not stay on disk")

    def test_running_offline_volume_fails_but_the_rest_is_backed_up(self) -> None:
        self.assertEqual(self.run_backup(mongo_running=True).returncode, 1)
        self.assertTrue((self.dir / "seen/staging/app_data/app.db").exists())
        self.assertFalse((self.dir / "seen/staging/mongo").exists())
        self.assertIn("status=down", self.pushes[0])

    def test_failed_upload_never_prunes_and_pushes_down(self) -> None:
        self.assertEqual(self.run_backup(restic_fails="backup").returncode, 1)
        self.assertNotIn("forget", (self.dir / "restic.log").read_text())
        self.assertIn("status=down", self.pushes[0])


if __name__ == "__main__":
    unittest.main()
