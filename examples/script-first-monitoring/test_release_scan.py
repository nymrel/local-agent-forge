import unittest
from unittest.mock import patch

from release_scan import report, parse_version, read_feed

class ReleaseRadarTest(unittest.TestCase):
    def test_first_observation_only_sets_baseline(self):
        self.assertFalse(report({}, {"codex": "0.174.0"})["needs_review"])
    def test_one_new_version(self):
        r = report({"codex": "0.169.0"}, {"codex": "0.174.0"})
        self.assertEqual(r["updates"]["codex"]["to"], "0.174.0")
    def test_healthy_repeat(self):
        self.assertFalse(report({"codex": "0.174.0"}, {"codex": "0.174.0"})["needs_review"])
    def test_outage_keeps_last_success(self):
        r = report({"codex": "0.174.0"}, {"codex": {"error": "offline"}})
        self.assertEqual(r["baseline"]["codex"], "0.174.0")
        self.assertIn("codex", r["errors"])
        self.assertTrue(r["needs_review"])

    def test_partial_outage_keeps_successful_observation_and_requires_review(self):
        r = report(
            {"codex": "0.174.0", "wrangler": "4.1.0"},
            {"codex": "0.174.0", "wrangler": {"error": "offline"}},
        )
        self.assertEqual(r["baseline"], {"codex": "0.174.0", "wrangler": "4.1.0"})
        self.assertEqual(r["updates"], {})
        self.assertTrue(r["needs_review"])

    def test_first_observation_unavailable_requires_review(self):
        r = report({}, {"codex": {"error": "offline"}})
        self.assertEqual(r["baseline"], {})
        self.assertTrue(r["needs_review"])
    def test_feed_rollback_never_rewrites_baseline(self):
        r = report({"codex": "0.174.0"}, {"codex": "0.173.0"})
        self.assertTrue(r["needs_review"])
        self.assertEqual(r["baseline"]["codex"], "0.174.0")
    def test_strict_semver(self):
        self.assertEqual(parse_version("v2.106.1"), (2,106,1))
        for bad in ("2.4.5-alpha.1", "https://example.com", "2.4", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_version(bad)
    def test_unknown_feed_never_opens_a_connection(self):
        with patch("release_scan.http.client.HTTPSConnection") as connect:
            self.assertIn("error", read_feed("unknown")[1])
            connect.assert_not_called()

    def test_redirect_is_an_error_and_connection_closes(self):
        with patch("release_scan.http.client.HTTPSConnection") as connect:
            conn = connect.return_value
            conn.getresponse.return_value.status = 302
            self.assertIn("error", read_feed("codex")[1])
            conn.getresponse.return_value.read.assert_not_called()
            conn.close.assert_called_once()
