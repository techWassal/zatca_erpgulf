"""Unit tests for techWassal rule Z-POS-1 (is_consolidated_invoice).

Plain unittest, no frappe import: runs under `bench run-tests --module
zatca_erpgulf.zatca_erpgulf.test_consolidated` and under `python -m unittest`.
"""

import unittest

from zatca_erpgulf.zatca_erpgulf.consolidated import CONSOLIDATED_STATUS, is_consolidated_invoice


class TestIsConsolidatedInvoice(unittest.TestCase):
    def test_merged_sales_invoice_is_consolidated(self):
        self.assertTrue(is_consolidated_invoice({"doctype": "Sales Invoice", "is_consolidated": 1}))

    def test_merged_credit_note_is_consolidated(self):
        self.assertTrue(is_consolidated_invoice({"doctype": "Sales Invoice", "is_consolidated": 1, "is_return": 1}))

    def test_ordinary_sales_invoice_is_not(self):
        # Negative control: an invoice issued on its own is still signed and reported.
        self.assertFalse(is_consolidated_invoice({"doctype": "Sales Invoice", "is_consolidated": 0}))
        self.assertFalse(is_consolidated_invoice({"doctype": "Sales Invoice"}))

    def test_pos_invoice_is_never_consolidated_here(self):
        self.assertFalse(is_consolidated_invoice({"doctype": "POS Invoice", "is_consolidated": 1}))

    def test_none_and_plain_dict(self):
        self.assertFalse(is_consolidated_invoice(None))
        self.assertTrue(is_consolidated_invoice({"is_consolidated": 1}))

    def test_status_is_not_one_the_scheduler_resends(self):
        self.assertNotIn(CONSOLIDATED_STATUS, ("Not Submitted", "503 Service Unavailable"))


if __name__ == "__main__":
    unittest.main()
