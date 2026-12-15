"""Run: python3 test_analyze.py   Checks the math on small files where the right answer is known."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_sales as a


def run(text, wage=0.0, given=None):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8"); f.write(text); f.close()
    try:
        return a.analyze(f.name, given, wage)
    finally:
        os.unlink(f.name)


BASE = "Date,Service,Price,Materials cost,Labor hours,Customer\n"


class T(unittest.TestCase):
    def test_per_hour(self):
        A = run(BASE + "2026-01-01,Roof,650,140,5,Ann\n2026-01-02,Windows,260,35,6.5,Bo\n")
        r = {g["name"]: g for g in A["S"]}
        self.assertAlmostEqual(r["Roof"]["rate"], 102); self.assertAlmostEqual(r["Windows"]["rate"], 225 / 6.5)
        self.assertAlmostEqual(A["T"]["left"], 735); self.assertAlmostEqual(A["T"]["hours"], 11.5)

    def test_wage(self):
        A = run(BASE + "2026-01-01,Roof,650,140,5,Ann\n", wage=20)
        self.assertAlmostEqual(A["T"]["left"], 410); self.assertAlmostEqual(A["T"]["rate"], 82)

    def test_messy(self):
        A = run("﻿When;Job;Total;Supplies;Hrs;Client\n1/5/2026;roof wash;$1,650.00;$140;5 hrs;Ann\n1/6/2026;Roof  Wash;650;140;5;ann\n1/7/2026;Roof wash;;140;5;Bo\n1/8/2026;Roof wash;-650;0;5;Bo\n;Total;2300;;;\n")
        self.assertEqual(A["T"]["jobs"], 2); self.assertEqual(len(A["S"]), 1); self.assertEqual(len(A["C"]), 1)
        self.assertEqual(len(A["skipped"]), 3); self.assertAlmostEqual(A["T"]["sales"], 2300)

    def test_safety_net(self):
        """15 of 71 lost at $325 still makes today's money. 16 lost doesn't."""
        A = run(BASE + "2026-01-01,Windows,260,35,6.5,A\n" * 71 + "2026-01-01,Roof,650,140,5,B\n" * 17)
        c = a.change(A); p = c["pick"]
        self.assertEqual((c["g"]["name"], p["price"], p["lose"]), ("Windows", 325, 15))
        self.assertGreaterEqual(56 * 290, 71 * 225); self.assertLess(55 * 290, 71 * 225)

    def test_no_bad_job(self):
        self.assertIsNone(a.change(run(BASE + "2026-01-01,Roof,650,140,5,A\n" * 5)))

    def test_no_customer_or_cost(self):
        A = run("Service,Price,Hours\nCut,40,1\nColor,120,2.5\n" + "Cut,40,1\n" * 6)
        h = a.report(A, "Salon"); self.assertIn("no customer names", h); self.assertIn("No materials column", h)

    def test_text_is_safe(self):
        h = a.report(run(BASE + "2026-01-01,<script>x</script>,650,140,5,<b>Ann\n2026-01-01,B,60,14,5,C\n"), "X")
        self.assertNotIn("<script>", h); self.assertNotIn("<b>Ann", h)

    def test_losing_money(self):
        A = run(BASE + "2026-01-01,Lights,100,150,5,A\n" * 5 + "2026-01-01,Roof,650,140,5,B\n" * 5)
        self.assertLess(A["S"][-1]["rate"], 0); a.report(A, "X")


if __name__ == "__main__":
    unittest.main()
