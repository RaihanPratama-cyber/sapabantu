import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sapabantu import (Household, check_eligibility, haversine_km,
                       nearest_services, parse_sms, report)

def elig(h, name):
    return next(r for r in check_eligibility(h) if name in r["program"])

class TestSapaBantu(unittest.TestCase):
    def setUp(self):
        self.poor = Household(1_200_000, 4, children_school=2, elderly=1,
                              lat=0.5071, lon=101.4478)
        self.rich = Household(20_000_000, 2, lat=0.5071, lon=101.4478)

    def test_per_capita(self): self.assertEqual(self.poor.per_capita, 300_000)
    def test_pkh_eligible(self): self.assertTrue(elig(self.poor, "PKH")["eligible"])
    def test_pkh_rich_no(self): self.assertFalse(elig(self.rich, "PKH")["eligible"])
    def test_bpjs_pbi(self): self.assertTrue(elig(self.poor, "BPJS")["eligible"])
    def test_bpjs_has_no(self):
        h = Household(800_000, 4, has_bpjs=True)
        self.assertFalse(elig(h, "BPJS")["eligible"])
    def test_kip(self): self.assertTrue(elig(self.poor, "KIP")["eligible"])
    def test_sembako(self): self.assertTrue(elig(self.poor, "Sembako")["eligible"])
    def test_disaster(self):
        self.assertFalse(elig(self.poor, "Bencana")["eligible"])
        h = Household(5_000_000, 3, disaster_affected=True)
        self.assertTrue(elig(h, "Bencana")["eligible"])
    def test_reasons_explainable(self):
        for r in check_eligibility(self.poor):
            self.assertTrue(r["reasons"])
    def test_haversine_zero(self): self.assertAlmostEqual(haversine_km(0,0,0,0), 0)
    def test_haversine_known(self):
        d = haversine_km(0.5071,101.4478,-6.2,106.8167)  # Pekanbaru-Jakarta
        self.assertTrue(900 < d < 1100)
    def test_nearest_sorted(self):
        rows = nearest_services(self.poor, limit=3)
        self.assertEqual([r["distance_km"] for r in rows],
                         sorted(r["distance_km"] for r in rows))
    def test_nearest_kind_filter(self):
        rows = nearest_services(self.poor, kind="health")
        self.assertTrue(all(r["kind"] == "health" for r in rows))
    def test_parse_sms(self):
        q = parse_sms("BANSOS 4 orang 1200000 2 anak")
        self.assertEqual((q["kind"], q["members"], q["income"], q["children_school"]),
                         ("social", 4, 1200000, 2))
    def test_report(self): self.assertIn("LAYAK", report(self.poor))

if __name__ == "__main__":
    unittest.main()
