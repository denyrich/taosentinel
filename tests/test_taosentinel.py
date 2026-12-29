import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from taosentinel.core import score_subnet, analyze, all_alerts, diff_snapshots, hhi, webhook_payload, grade
from taosentinel.providers import load_snapshot, ProviderError
from taosentinel.cli import main

HEALTHY = {"netuid": 64, "name": "Chutes", "price_tao": 0.10, "ema_price_tao": 0.099,
           "emission_pct": 2.0, "pool_tao": 20000, "validators": 64, "miners": 220,
           "max_uids": 256, "validator_stakes": [1000] * 20}
DYING = {"netuid": 99, "name": "Dying", "price_tao": 0.001, "ema_price_tao": 0.002,
         "emission_pct": 0.01, "pool_tao": 50, "validators": 4, "miners": 255,
         "max_uids": 256, "validator_stakes": [9000, 100, 100]}

class TestScoring(unittest.TestCase):
    def test_healthy_beats_dying(self):
        self.assertGreater(score_subnet(HEALTHY).score, score_subnet(DYING).score + 30)
    def test_score_bounds_and_components_sum(self):
        for sn in (HEALTHY, DYING, {"netuid": 1}):
            s = score_subnet(sn)
            self.assertTrue(0 <= s.score <= 100)
            self.assertAlmostEqual(sum(s.components.values()), s.score, places=1)
    def test_missing_fields_neutral_not_crash(self):
        s = score_subnet({"netuid": 7})
        self.assertEqual(s.components["price_stability"], 7.5)
        self.assertEqual(s.name, "SN7")
    def test_missing_fields_no_false_dereg(self):
        s = score_subnet({"netuid": 7})
        self.assertNotIn("DEREG_RISK", [a.code for a in s.alerts])
        self.assertEqual(s.components["emission"], 12.5)
    def test_nan_negative_invalid_neutral(self):
        s = score_subnet({"netuid": 8, "emission_pct": float("nan"), "pool_tao": -5,
                          "validators": "x", "price_tao": float("inf"),
                          "validator_stakes": [float("nan"), -1, "x"]})
        self.assertTrue(0 <= s.score <= 100)
        self.assertFalse([a for a in s.alerts if a.code in ("LOW_EMISSION", "THIN_LIQUIDITY")])
    def test_zero_validators_critical(self):
        s = score_subnet(dict(HEALTHY, validators=0))
        self.assertIn(("FEW_VALIDATORS", "critical"),
                      [(a.code, a.severity) for a in s.alerts])
    def test_hhi_ignores_invalid(self):
        self.assertAlmostEqual(hhi([1, 1, float("nan"), -9]), 0.5)
        self.assertIsNone(hhi([0, -1]))
    def test_dereg_risk_alert(self):
        codes = [a.code for a in score_subnet(DYING).alerts]
        for c in ("LOW_EMISSION", "THIN_LIQUIDITY", "DEREG_RISK", "EMA_DIVERGENCE",
                  "VALIDATOR_CONCENTRATION", "FEW_VALIDATORS"):
            self.assertIn(c, codes)
    def test_healthy_no_critical(self):
        self.assertFalse([a for a in score_subnet(HEALTHY).alerts if a.severity == "critical"])
    def test_hhi(self):
        self.assertAlmostEqual(hhi([1, 1, 1, 1]), 0.25)
        self.assertAlmostEqual(hhi([10]), 1.0)
        self.assertIsNone(hhi([])); self.assertIsNone(hhi(None))
    def test_grades(self):
        self.assertEqual([grade(x) for x in (90, 70, 55, 40, 10)], list("ABCDF"))
    def test_analyze_sorted(self):
        scores = [s.score for s in analyze([DYING, HEALTHY])]
        self.assertEqual(scores, sorted(scores, reverse=True))

class TestDiff(unittest.TestCase):
    def test_price_emission_exodus_new_removed(self):
        old = [dict(HEALTHY), {"netuid": 5, "price_tao": .05, "emission_pct": 1.0, "validators": 60}]
        new = [dict(HEALTHY, price_tao=0.07, emission_pct=1.0, validators=40),
               {"netuid": 6, "price_tao": .01, "emission_pct": .1, "validators": 20}]
        codes = {(a.netuid, a.code) for a in diff_snapshots(old, new)}
        self.assertIn((64, "PRICE_DROP"), codes)
        self.assertIn((64, "EMISSION_DROP"), codes)
        self.assertIn((64, "VALIDATOR_EXODUS"), codes)
        self.assertIn((6, "NEW_SUBNET"), codes)
        self.assertIn((5, "REMOVED_SUBNET"), codes)
    def test_no_change_no_alerts(self):
        self.assertEqual(diff_snapshots([HEALTHY], [dict(HEALTHY)]), [])

class TestProvidersAndCli(unittest.TestCase):
    def test_sample_snapshot_loads(self):
        rows = load_snapshot(os.path.join(os.path.dirname(__file__), "..", "data", "sample_snapshot.json"))
        self.assertEqual(len(rows), 12)
        self.assertTrue(all_alerts(rows))  # sample deliberately contains anomalies
    def test_bad_snapshot_rejected(self):
        p = "/tmp/bad_snap.json"; json.dump([{"name": "x"}], open(p, "w"))
        with self.assertRaises(ProviderError): load_snapshot(p)
    def test_webhook_payload(self):
        p = webhook_payload(all_alerts([DYING]))
        self.assertIn("DEREG_RISK", p["text"]); self.assertTrue(p["alerts"])
    def test_cli_analyze_json(self):
        self.assertEqual(main(["analyze", "--format", "json"]), 0)
    def test_cli_diff(self):
        base = os.path.join(os.path.dirname(__file__), "..", "data")
        self.assertIn(main(["diff", f"{base}/sample_snapshot_prev.json",
                            f"{base}/sample_snapshot.json"]), (0, 1))
    def test_cli_bad_snapshot_exit_2(self):
        self.assertEqual(main(["analyze", "--snapshot", "/tmp/bad_snap.json"]), 2)
        self.assertEqual(main(["analyze", "--limit", "0"]), 2)

if __name__ == "__main__":
    unittest.main()
