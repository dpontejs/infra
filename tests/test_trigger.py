"""trigger.py with a fake `geral` module and a fake GitHub: python3 -m unittest discover -s tests"""

import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "k8s/geral/trigger.py"
DUE = "vasco\tpre\t2026-10-18\tPré-jogo — 18/10/2026\nnautico\tpre\t2026-10-18\tPré-jogo\tsend\n"


class TriggerTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        (self.dir / "geral.py").write_text(f"import sys; sys.stdout.reconfigure(encoding='utf-8'); print({DUE!r}, end='')")
        self.inputs, self.fail_team = [], ""
        test = self

        class GitHub(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                inputs = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["inputs"]
                test.inputs.append(inputs)
                self.send_response(500 if inputs["team"] == test.fail_team else 204)
                self.end_headers()

            def log_message(self, *args: object) -> None:
                pass

        self.server = HTTPServer(("127.0.0.1", 0), GitHub)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def run_trigger(self) -> int:
        env = os.environ | {
            "PYTHONPATH": str(self.dir), "STATE_FILE": str(self.dir / "state"), "GITHUB_TOKEN": "t",
            "DISPATCH_URL": f"http://127.0.0.1:{self.server.server_port}/",
        }
        return subprocess.run([sys.executable, str(SCRIPT)], env=env, capture_output=True).returncode

    def test_dispatches_each_edition_once(self) -> None:
        self.assertEqual((self.run_trigger(), self.run_trigger()), (0, 0))
        self.assertEqual([i["team"] for i in self.inputs], ["vasco", "nautico"])
        self.assertEqual([i.get("stage") for i in self.inputs], [None, "send"])
        self.assertIn("nautico|Pré-jogo|send", (self.dir / "state").read_text())

    def test_failed_dispatch_is_retried_and_does_not_block_the_others(self) -> None:
        self.fail_team = "vasco"
        self.assertEqual(self.run_trigger(), 1)
        self.fail_team = ""
        self.assertEqual(self.run_trigger(), 0)
        self.assertEqual([i["team"] for i in self.inputs], ["vasco", "nautico", "vasco"])


if __name__ == "__main__":
    unittest.main()
