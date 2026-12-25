"""python3 -m unittest discover -s tests"""

import importlib.util
import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

spec = importlib.util.spec_from_file_location("check", Path(__file__).resolve().parent.parent / "k8s/backup/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
NOW = datetime(2026, 12, 26, 11, tzinfo=timezone.utc)


def snapshots(*hours_ago: int) -> str:
    return json.dumps([{"time": f"{NOW - timedelta(hours=h):%Y-%m-%dT%H:%M:%S}.123456789Z"} for h in hours_ago])


class CheckTest(unittest.TestCase):
    def test_recent_backup_is_fine_even_with_old_ones(self) -> None:
        self.assertIsNone(check.problem(snapshots(200, 4), NOW))

    def test_old_missing_or_unreadable_backup_is_a_problem(self) -> None:
        for text in (snapshots(27), "[]", "", "null", "Fatal: wrong password"):
            self.assertIsNotNone(check.problem(text, NOW), text)


if __name__ == "__main__":
    unittest.main()
