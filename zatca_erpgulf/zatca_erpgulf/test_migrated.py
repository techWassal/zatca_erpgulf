"""Unit tests for techWassal rule Z-8 (is_migrated_invoice).

Plain unittest, no frappe import: runs under `bench run-tests --module
zatca_erpgulf.zatca_erpgulf.test_migrated` and under `python -m unittest`.
"""

import unittest

from zatca_erpgulf.zatca_erpgulf.migrated import is_migrated_invoice


class TestIsMigratedInvoice(unittest.TestCase):
    def test_opening_invoice_is_migrated(self):
        self.assertTrue(is_migrated_invoice({"is_opening": "Yes"}))

    def test_wassal_flag_is_migrated(self):
        self.assertTrue(is_migrated_invoice({"is_opening": "No", "custom_wassal_migrated": 1}))

    def test_ordinary_invoice_is_not_migrated(self):
        self.assertFalse(is_migrated_invoice({"is_opening": "No", "custom_wassal_migrated": 0}))

    def test_missing_fields_are_not_migrated(self):
        # custom_wassal_migrated does not exist until wassal_erp creates it.
        self.assertFalse(is_migrated_invoice({}))

    def test_none_doc_is_not_migrated(self):
        self.assertFalse(is_migrated_invoice(None))

    def test_return_against_migrated_is_judged_on_its_own_fields(self):
        credit_note = {"is_opening": "No", "is_return": 1, "return_against": "SINV-MIGRATED-1"}
        self.assertFalse(is_migrated_invoice(credit_note))


if __name__ == "__main__":
    unittest.main()
