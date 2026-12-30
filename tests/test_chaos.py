import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from chaos.experiment import naive, resilient, run, source, synthetic_feed
from chaos.faults import Chaos

SAFE = ["outage", "bad_envelope", "duplicate", "reorder", "junk"]


class Tests(unittest.TestCase):
    def test_baseline_passes(self):
        self.assertEqual(run(naive, []), 50)
        self.assertEqual(run(resilient, []), 50)

    def test_resilient_survives_recoverable_faults(self):
        self.assertEqual(run(resilient, SAFE), 50)

    def test_naive_fails_under_outage(self):
        self.assertLess(run(naive, ["outage"]), 50)

    def test_drop_exposes_a_real_gap(self):
        self.assertLess(run(resilient, ["drop"], rate=1.0), 50)

    def test_same_seed_same_result(self):
        def once():
            fetch = Chaos(source(synthetic_feed()), ["reorder", "drop"], seed=4)
            return [fetch(i) for i in range(0, 30, 5)]
        self.assertEqual(once(), once())

    def test_config_is_validated(self):
        with self.assertRaises(ValueError):
            Chaos(None, ["nope"])
        with self.assertRaises(ValueError):
            Chaos(None, [], rate=2)

    def test_retry_budget(self):
        with self.assertRaises(RuntimeError):
            resilient(Chaos(source(synthetic_feed()), ["outage"], rate=1.0), 60)


if __name__ == "__main__":
    unittest.main()
