import unittest
from datetime import date
from pilot import classify, kev_before_publication, source_role, standardized_rows, MODELS

class PilotTests(unittest.TestCase):
    def test_source_identity(self):
        self.assertEqual(source_role({"source": "NVD@NIST.GOV", "type": "Secondary"}, "a"), "nist")
        self.assertEqual(source_role({"source": "third", "type": "Primary"}, "a"), "other")
        self.assertEqual(source_role({"source": "A"}, "a"), "publisher")

    def test_schema(self):
        record = {"id": "CVE-2024-1000", "sourceIdentifier": "test", "metrics": {}}
        self.assertEqual(classify(record)[0], "none")
        data = {"version": "3.0", "vectorString": "CVSS:3.0/AV:N", "baseSeverity": "HIGH", "baseScore": 8}
        record["metrics"]["cvssMetricV31"] = [{"source": "test", "cvssData": data}]
        with self.assertRaises(ValueError):
            classify(record)

    def test_conflicting_vectors(self):
        metrics = [{"source": "test", "cvssData": dict(version="3.1", vectorString=v,
                    baseSeverity="HIGH", baseScore=8)} for v in ("CVSS:3.1/AV:N", "CVSS:3.1/AV:L")]
        _, refs = classify({"id": "x", "sourceIdentifier": "test", "metrics": {"cvssMetricV31": metrics}})
        self.assertIsNone(refs["publisher"])

    def test_no_future_kev(self):
        day = date.fromisoformat
        pub = day("2024-07-02")
        for added in (None, pub, day("2024-07-03")):
            self.assertFalse(kev_before_publication(added, pub))
        self.assertTrue(kev_before_publication(day("2024-07-01"), pub))

    def test_publisher_composition(self):

        cells = {(MODELS[0],"a"): {True: dict(n=20,correct=20), False: dict(n=80,correct=80)},
                 (MODELS[0],"b"): {True: dict(n=80,correct=0), False: dict(n=20,correct=0)}}
        row = next(row for row in standardized_rows(cells) if row[1] == 20)
        self.assertEqual(row[2:7], (2, 200, .5, .5, 0.))

if __name__ == "__main__":
    unittest.main()
