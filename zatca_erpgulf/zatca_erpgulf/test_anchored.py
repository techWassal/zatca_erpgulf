"""Unit tests for anchored.py: the XML copy of an invoice priced with VAT.

Plain unittest, no frappe import: runs under `bench run-tests --module zatca_erpgulf.zatca_erpgulf.test_anchored` and
under `python -m unittest`.
"""

import unittest
from decimal import Decimal

from zatca_erpgulf.zatca_erpgulf import anchored


class Row:
    """The little of a frappe Document that anchored.py uses."""

    def __init__(self, **values):
        self.__dict__.update(values)

    def get(self, key, default=None):
        return self.__dict__.get(key, default)


def line(gross, net, qty=1, **more):
    return Row(**{"item_tax_template": "VAT 15", "qty": qty, "rate": gross / qty, "amount": gross, "net_amount": net,
                  "flags": Row(), **more})


def invoice(*items, **more):
    net = round(sum(i.net_amount for i in items), 2)
    vat = round(sum(i.amount for i in items) - net, 2)
    values = {"doctype": "Sales Invoice", anchored.MARK: 1, "currency": "SAR", "items": list(items), "net_total": net,
              "total_taxes_and_charges": vat, "total": net + vat, "discount_amount": 0, "flags": Row(),
              "taxes": [Row(included_in_print_rate=1, rate=15)], **more}
    return Row(**values)


class TestAnchored(unittest.TestCase):
    def test_the_copy_is_a_net_invoice(self):
        doc = anchored.as_net(invoice(line(10.0, 8.70), line(33.0, 28.70, qty=3)))
        self.assertEqual([i.amount for i in doc.items], [8.70, 28.70])
        self.assertEqual(doc.total, 37.40)
        self.assertEqual(doc.taxes[0].included_in_print_rate, 0)
        self.assertEqual(f"{doc.items[1].rate:.6f}", "9.566667")

    def test_the_vat_is_the_books_not_net_times_the_rate(self):
        # 10.00 with VAT: 8.70 + 1.30. Net x 15% is 1.31, which would make the invoice 10.01.
        doc = anchored.as_net(invoice(line(10.0, 8.70)))
        self.assertEqual(anchored.line_vat(doc, doc.items[0], Decimal("1.31")), Decimal("1.30"))
        self.assertEqual(anchored.category_vat(doc, doc.items, Decimal("8.70"), 15, Decimal("1.31")), Decimal("1.30"))

    def test_a_credit_note_gives_magnitudes(self):
        doc = anchored.as_net(invoice(line(-10.0, -8.69, qty=-1), is_return=1))
        self.assertEqual(anchored.category_vat(doc, doc.items, Decimal("8.69"), 15, Decimal("1.30")), Decimal("1.31"))
        self.assertEqual(doc.items[0].rate, 8.69)

    def test_an_unmarked_invoice_is_not_touched(self):
        # Negative control: an ordinary invoice keeps the VAT that was worked out for it.
        doc = invoice(line(10.0, 8.70), **{anchored.MARK: 0})
        before = [dict(vars(doc)), [dict(vars(i)) for i in doc.items]]
        self.assertIs(anchored.as_net(doc), doc)
        self.assertEqual([dict(vars(doc)), [dict(vars(i)) for i in doc.items]], before)
        self.assertEqual(anchored.line_vat(doc, doc.items[0], Decimal("1.31")), Decimal("1.31"))
        self.assertEqual(anchored.category_vat(doc, doc.items, Decimal("8.70"), 15, Decimal("1.31")), Decimal("1.31"))

    def test_a_pos_invoice_is_never_anchored_here(self):
        self.assertFalse(anchored.is_anchored({"doctype": "POS Invoice", anchored.MARK: 1}))
        self.assertFalse(anchored.is_anchored(None))

    def test_figures_that_do_not_agree_are_refused(self):
        for bad in (
            invoice(line(10.0, 8.70), total_taxes_and_charges=1.31),
            invoice(line(10.0, 8.70), net_total=8.69),
            invoice(line(10.0, 8.70), discount_amount=1),
            invoice(line(10.0, 8.70), currency="USD"),
            invoice(line(10.0, 8.70), custom_zatca_nominal_invoice=1),
            invoice(line(10.0, 8.70), custom_advances_copy=[Row()]),
            invoice(line(10.0, 8.70, item_tax_template=None)),
        ):
            with self.assertRaises(anchored.NotAnchorable):
                anchored.as_net(bad)
            with self.assertRaises(anchored.NotAnchorable):
                anchored.refuse(bad, lambda _: ("Standard", 15))

    def test_refuse_at_submit_reads_the_templates_and_changes_nothing(self):
        templates = {"VAT 15": ("Standard", 15), "Zero": ("Zero Rated", 0), "Five": ("Standard", 5)}
        good = invoice(line(-10.0, -8.70, qty=-1), line(-7.0, -7.0, qty=-1, item_tax_template="Zero"), is_return=1)
        before = [dict(vars(i)) for i in good.items]
        anchored.refuse(good, templates.get)
        self.assertEqual([dict(vars(i)) for i in good.items], before)
        for bad, rates in (
            (invoice(line(10.0, 8.70), line(10.5, 10.0, item_tax_template="Five")), templates),
            # A zero-rated template without a row is read as 15% by the XML.
            (invoice(line(7.0, 7.0, item_tax_template="Zero")), {"Zero": ("Zero Rated", 15)}),
            (invoice(line(10.0, 8.72)), templates),
        ):
            with self.assertRaises(anchored.NotAnchorable):
                anchored.refuse(bad, rates.get)
        # Negative control: what is not marked is not looked at.
        anchored.refuse(invoice(line(10.0, 5.0, item_tax_template=None), **{anchored.MARK: 0}), None)

    def test_vat_two_halalas_away_from_the_rate_is_refused(self):
        doc = anchored.as_net(invoice(line(10.0, 8.72)))
        with self.assertRaises(anchored.NotAnchorable):
            anchored.category_vat(doc, doc.items, Decimal("8.72"), 15, Decimal("1.31"))


if __name__ == "__main__":
    unittest.main()
