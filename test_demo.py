from demo import naive,report,sample
from unittest import TestCase

class Reconciliation(TestCase):
    def setUp(self):
        self.db=sample()
        self.addCleanup(self.db.close)
    def test_inflated_spend(self):
        self.assertEqual(naive(self.db),36000)
        self.assertEqual(report(self.db)[0][3:],(12000,3,2,25000))
    def test_no_leads(self):
        self.assertEqual(report(self.db)[1][3:],(3000,0,0,0))
    def test_unknown(self):
        self.assertEqual(report(self.db)[2][3:],(None,1,1,8000))
    def test_late_payment(self):
        self.assertEqual(report(self.db,'2026-12-20')[0][6],34000)
    def test_totals(self):
        rows=report(self.db)
        self.assertEqual(sum(r[3] or 0 for r in rows),15000)
        self.assertEqual(sum(r[6] for r in rows),33000)
    def test_multiple_ad_rows(self):
        self.db.execute("INSERT INTO ads VALUES ('2026-12-04','A','48152',600)")
        self.assertEqual(report(self.db)[0][3:],(12600,3,2,25000))
