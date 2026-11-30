import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from fake_apify import FakeApify  # noqa: E402

STATE = {}


def fake_jobs(inp):
    name = inp["watchName"]
    if inp["companies"] == ["nope"]:
        return [{"changeType": "error", "company": "nope", "error": "board not found"}]
    if name not in STATE:
        STATE[name] = 1
        return [{"changeType": "baseline", "title": "Engineer", "board": "gitlab", "url": "https://x/1"}] if inp["includeBaseline"] else []
    return [
        {"changeType": "new", "title": "Data Engineer", "companyName": "GitLab", "board": "gitlab", "location": "Remote", "remote": True, "url": "https://x/2", "salary": "$100k"},
        {"changeType": "closed", "title": "Engineer", "board": "gitlab", "url": "https://x/1", "daysOpen": 12},
    ]


class WatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake = FakeApify()
        cls.fake.results["halhalha~career-jobs-tracker"] = fake_jobs

    @classmethod
    def tearDownClass(cls):
        cls.fake.close()

    def run_watch(self, **env):
        tmp = Path(tempfile.mkdtemp())
        e = {**os.environ, "APIFY_API_BASE": self.fake.url, "GITHUB_OUTPUT": str(tmp / "out"), "GITHUB_STEP_SUMMARY": str(tmp / "sum"),
             "INPUT_MARKDOWN": str(tmp / "jobs.md"), "INPUT_REPORT": str(tmp / "jobs.json"), "INPUT_TOKEN": "good",
             "GITHUB_REPOSITORY": "acme/job-alerts", **env}
        p = subprocess.run([sys.executable, str(HERE / "watch.py")], env=e, capture_output=True, text=True, encoding="utf-8", timeout=60)
        read = lambda n: (tmp / n).read_text(encoding="utf-8") if (tmp / n).exists() else ""  # noqa: E731
        return p, read("out"), read("jobs.md")

    def test_first_run_then_changes(self):
        p, out, md = self.run_watch(INPUT_COMPANIES="gitlab\nlever:leverdemo", INPUT_TITLES="engineer, data")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("has-changes=false", out)
        self.assertIn("starting point", md)
        inp = self.fake.calls[-1]["input"]
        self.assertEqual(inp["watchName"], "gh-acme-job-alerts")
        self.assertEqual(inp["companies"], ["gitlab", "lever:leverdemo"])
        self.assertEqual(inp["titleKeywords"], ["engineer", "data"])
        p, out, md = self.run_watch(INPUT_COMPANIES="gitlab\nlever:leverdemo")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("new=1", out)
        self.assertIn("closed=1", out)
        self.assertIn("has-changes=true", out)
        self.assertIn("[Data Engineer](https://x/2) · GitLab · Remote, remote ($100k)", md)
        self.assertIn("open 12 days", md)

    def test_custom_watch_name_is_cleaned(self):
        p, _, _ = self.run_watch(INPUT_COMPANIES="gitlab", INPUT_WATCH="my jobs/2026!", INPUT_BASELINE="false")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(self.fake.calls[-1]["input"]["watchName"], "my-jobs-2026")
        self.assertFalse(self.fake.calls[-1]["input"]["includeBaseline"])

    def test_all_boards_failed(self):
        p, _, md = self.run_watch(INPUT_COMPANIES="nope", INPUT_WATCH="w2")
        self.assertEqual(p.returncode, 1)
        self.assertIn("Not read: nope", md)

    def test_missing_companies(self):
        p, _, _ = self.run_watch(INPUT_COMPANIES="")
        self.assertEqual(p.returncode, 1)
        self.assertIn("companies is empty", p.stdout)


if __name__ == "__main__":
    unittest.main()
