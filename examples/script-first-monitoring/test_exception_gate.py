import unittest

from exception_gate import Plan, plan

class GateTest(unittest.TestCase):
    def test_starts_quiet(self):
        self.assertEqual(plan([], []), Plan((), ()))

    def test_duplicates_emit_once(self):
        self.assertEqual(plan([], ["queue", "queue"]), Plan(("queue",), ("queue",)))
        self.assertEqual(plan(["queue"], ["queue"]).events, ())

    def test_different_signal_emits_without_replaying_old_signal(self):
        self.assertEqual(plan(["queue"], ["queue", "disk"]).events, ("disk",))

    def test_outage_preserves_known_failures(self):
        self.assertEqual(
            plan(["queue"], None),
            Plan(("source-unavailable",), ("queue", "source-unavailable")),
        )
        self.assertEqual(plan(["source-unavailable", "queue"], None).events, ())

    def test_recovery_does_not_realert_unresolved_failure(self):
        self.assertEqual(
            plan(["queue", "source-unavailable"], ["queue"]), Plan((), ("queue",))
        )

    def test_authoritative_clear_allows_signal_to_reopen(self):
        cleared = plan(["queue"], [])
        self.assertEqual(plan(cleared.active, ["queue"]).events, ("queue",))

    def test_invalid_observations_cannot_clear_state(self):
        for invalid in ("queue", ["  "], ["source-unavailable"], [None]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                plan(["queue"], invalid)