import unittest
import numpy as np
from ranking import contrast, crossing, paired_counts
from temporal import estimate_from_selected, normalize
from collections import Counter
from scope_audit import base_metrics

class RankingTests(unittest.TestCase):
    def test_shared_labels_have_zero_source_effect(self):
        v = paired_counts("LOW","HIGH",("HIGH","HIGH"))
        self.assertEqual(contrast(v,0,"accuracy"),contrast(v,1,"accuracy"))
        self.assertIsNone(crossing(v,"accuracy"))

    def test_crossing(self):
        v = paired_counts("LOW","HIGH",("LOW","HIGH"))
        self.assertEqual(crossing(v,"accuracy"),0.5)
        self.assertEqual(contrast(v,.5,"accuracy"),0.)

    def test_miss_rate_uses_mixed_denominator(self):
        v = paired_counts("HIGH","LOW",("LOW","HIGH"))
        v += paired_counts("HIGH","HIGH",("HIGH","HIGH"))
        self.assertAlmostEqual(contrast(v,.5,"high_miss_rate"),1/3)
        self.assertIsNone(crossing(v,"high_miss_rate"))

    def test_no_high_labels(self):
        v = paired_counts("LOW","HIGH",("LOW","LOW"))
        self.assertTrue(np.isnan(contrast(v,.5,"high_miss_rate")))

    def test_train_test_text_identity(self):
        self.assertEqual(normalize("A\n B"),normalize(" a  b "))

    def test_scope_audit_uses_base_metrics(self):
        first = "CVSS:3.1/AV:L/AC:H/PR:L/UI:R/S:U/C:N/I:L/A:N"
        reordered = "CVSS:3.1/AC:H/AV:L/A:N/C:N/I:L/PR:L/S:U/UI:R/E:F/RL:X"
        self.assertEqual(base_metrics(first),base_metrics(reordered))
        self.assertNotEqual(base_metrics(first),base_metrics(first.replace("PR:L","PR:H")))

    def test_reweighting_within_common_support(self):
        sides = {("m","a"):{True: Counter(n=20,correct=20),False: Counter(n=80,correct=80)},
                 ("m","b"):{True: Counter(n=80,correct=0),False: Counter(n=20,correct=0)}}
        row = next(estimate_from_selected(sides,["m"]))
        self.assertEqual(row[5:8],(.5,.2,.5))

if __name__ == "__main__":
    unittest.main()
