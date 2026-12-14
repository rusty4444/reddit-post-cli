"""Offline tests for reddit-post; no network or Reddit credentials needed."""
import importlib.machinery
import importlib.util
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "reddit-post"
loader = importlib.machinery.SourceFileLoader("reddit_post", str(SCRIPT))
spec = importlib.util.spec_from_loader("reddit_post", loader)
rp = importlib.util.module_from_spec(spec)
loader.exec_module(rp)


class FakeTemplates:
    def __init__(self, templates):
        self.templates = templates

    def user_selectable(self):
        return iter(self.templates)


class FakeSubreddit:
    display_name = "test"

    def __init__(self, templates=()):
        self.flair = mock.Mock()
        self.flair.link_templates = FakeTemplates(list(templates))
        self.submitted = None

    def submit(self, **kwargs):
        self.submitted = kwargs
        return mock.Mock(permalink="/r/test/comments/abc/")


class FakeReddit:
    def __init__(self, subreddit):
        self._sub = subreddit
        self.user = mock.Mock()
        self.user.me.return_value = mock.Mock(name="me", created_utc=0, link_karma=1, comment_karma=2)
        self.auth = mock.Mock(limits={})

    def subreddit(self, name):
        return self._sub


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name) / ".reddit"
        for name, value in (("CONFIG_DIR", d), ("CONFIG_PATH", d / "config.json")):
            p = mock.patch.object(rp, name, value)
            p.start()
            self.addCleanup(p.stop)

    def run_main(self, *argv):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["reddit-post", *argv]), redirect_stdout(out):
            rp.main()
        return out.getvalue()


class DispatchTests(Base):
    def test_status_runs_through_main(self):
        rp.save_config({"client_id": "a", "client_secret": "b", "username": "u", "password": "p"})
        with mock.patch.object(rp, "get_reddit", return_value=FakeReddit(FakeSubreddit())):
            out = self.run_main("status")
        self.assertIn("Authenticated as", out)

    def test_setup_runs_through_main(self):
        answers = iter(["id", "secret", "user"])
        with mock.patch("builtins.input", lambda _: next(answers)), \
                mock.patch.object(rp.getpass, "getpass", return_value=" pw "), \
                mock.patch.object(rp, "get_reddit", return_value=FakeReddit(FakeSubreddit())):
            out = self.run_main("setup")
        self.assertIn("Setup complete", out)
        saved = json.loads(rp.CONFIG_PATH.read_text())
        self.assertEqual(saved["password"], " pw ")  # not stripped


class ConfigPermissionTests(Base):
    def test_config_is_owner_only(self):
        old = os.umask(0o022)
        try:
            rp.save_config({"password": "x"})
        finally:
            os.umask(old)
        self.assertEqual(stat.S_IMODE(rp.CONFIG_PATH.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(rp.CONFIG_DIR.stat().st_mode), 0o700)

    def test_existing_loose_config_is_tightened(self):
        rp.CONFIG_DIR.mkdir()
        rp.CONFIG_PATH.write_text("{}")
        rp.CONFIG_PATH.chmod(0o644)
        rp.save_config({"password": "x"})
        self.assertEqual(stat.S_IMODE(rp.CONFIG_PATH.stat().st_mode), 0o600)


class FlairTests(Base):
    templates = [{"flair_text": "Discussion", "flair_template_id": "t-1"},
                 {"flair_text": "Help", "flair_template_id": "t-2"}]

    def submit(self, *argv):
        rp.save_config({"client_id": "a", "client_secret": "b", "username": "u", "password": "p"})
        sub = FakeSubreddit(self.templates)
        with mock.patch.object(rp, "get_reddit", return_value=FakeReddit(sub)):
            out = self.run_main(*argv)
        return sub, out

    def test_flair_text_resolved_to_template_id(self):
        sub, out = self.submit("text", "test", "Title", "Body", "--flair", "discussion")
        self.assertEqual(sub.submitted["flair_id"], "t-1")
        self.assertNotIn("flair_text", sub.submitted)
        self.assertEqual(sub.submitted["selftext"], "Body")

    def test_no_flair_sends_none(self):
        sub, _ = self.submit("link", "test", "Title", "https://example.com")
        self.assertIsNone(sub.submitted["flair_id"])
        self.assertEqual(sub.submitted["url"], "https://example.com")

    def test_unknown_flair_exits_without_posting(self):
        with self.assertRaises(SystemExit) as cm:
            self.submit("text", "test", "Title", "Body", "--flair", "Nope")
        self.assertEqual(cm.exception.code, 1)


if __name__ == "__main__":
    unittest.main()
