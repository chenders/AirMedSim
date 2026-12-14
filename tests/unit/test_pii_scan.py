"""Self-test for scripts/pii_scan.py (stdlib only; runs under pytest or unittest)."""

import importlib.util
import unittest
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "pii_scan", Path(__file__).resolve().parents[2] / "scripts" / "pii_scan.py"
)
assert _SPEC is not None and _SPEC.loader is not None
pii = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(pii)


def kinds(line):
    return {k for k, _ in pii.scan_line(line)}


class TestDetects(unittest.TestCase):
    def test_ssn(self):
        self.assertIn("ssn", kinds("ssn: 123-45-6789"))

    def test_card_luhn(self):
        self.assertIn("payment-card", kinds("card 4111 1111 1111 1111"))

    def test_personal_email(self):
        self.assertIn("email", kinds("contact jane.doe@gmail.com"))

    def test_phone(self):
        self.assertIn("phone", kinds("call (406) 442-2480"))

    def test_dob(self):
        self.assertIn("date-of-birth", kinds('"dob": "1961-04-12"'))

    def test_mrn(self):
        self.assertIn("medical-record-id", kinds("MRN: 00482913"))
        self.assertIn("medical-record-id", kinds('patient_id="MR-4482913"'))

    def test_patient_name(self):
        self.assertIn("patient-name", kinds("patient_name: John Smith"))


class TestIgnores(unittest.TestCase):
    def test_synthetic_and_code(self):
        for line in (
            'patient_id="patient-123"',
            'patient_id: "test-patient-1"',
            "patient_id=patient.id,",
            "ssn 000-12-3456",
            "card 4111 1111 1111 1112",
            "sha256:aa4111111111111111111111bb",
            "user@example.com",
            "phone (406) 555-0100",
            "version 1.2.3",
        ):
            with self.subTest(line=line):
                self.assertEqual(kinds(line), set())

    def test_mask_never_echoes_value(self):
        self.assertNotIn("6789", pii.mask("123-45-6789")[:-2])


if __name__ == "__main__":
    unittest.main()
