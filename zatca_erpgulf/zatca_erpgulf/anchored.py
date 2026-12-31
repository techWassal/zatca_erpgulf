"""techWassal: the XML of a Sales Invoice whose prices are kept WITH VAT (wassal-erp R-11, wassal-stores TDD 03, P-1).

wassal_erp marks such an invoice (``custom_wassal_gross_anchored``) and works its VAT out of the total: net = gross / 1.15,
VAT = gross - net, per VAT category. Its tax row is included in the print rate, and its items carry Item Tax Templates.
Two things stood in the way here: signing refused that pair, and the VAT was worked out again as net x 15%, which is one
halala away from the books in about one total in eight. The XML would then disagree with the invoice.

So the in-memory copy that the XML is built from is turned into a plain net invoice (``as_net``): the lines' ``rate`` and
``amount`` become the books' net, and the VAT of each line and category is READ from the books, never worked out again.
The copy is never saved. A document without the mark is returned untouched, so its XML stays what it was.

ZATCA's rules allow the one halala: BR-CO-17 and BR-S-09 accept net x rate +/- 0.01 (business rules of SDK 3.4.8, tried on
2026-12-31 over 60 documents; two halalas are caught). More than that is refused, not sent. A line's VAT has no rule of
its own: ZATCA's XML implementation standard 1.2 goes from BR-KSA-49 to 51, its section 10 says the document's VAT is
not the sum of the lines' rounded VAT, and the SDK looks only at net + VAT = the line with VAT (BR-KSA-51).

``refuse`` runs before anything is signed, while the invoice is being submitted: signing itself writes an error to the log
and goes on, so an invoice refused only there would never reach ZATCA and nobody would know.

Kept free of any frappe import so it can be unit-tested without a bench.
"""

from decimal import ROUND_HALF_UP, Decimal

MARK = "custom_wassal_gross_anchored"
CENT = Decimal("0.01")


class NotAnchorable(ValueError):
    """The marked invoice's own figures do not agree, so no XML is made from them."""


def is_anchored(doc):
    """True for a Sales Invoice (or credit note) that wassal_erp priced with VAT."""
    if doc is None or doc.get("doctype") not in (None, "Sales Invoice"):
        return False
    return bool(int(doc.get(MARK) or 0))


def _money(value):
    return Decimal(str(value or 0)).quantize(CENT, rounding=ROUND_HALF_UP)


def refuse(doc, template):
    """Raise NotAnchorable when the marked ``doc`` cannot be signed. Unmarked: nothing is looked at. Changes nothing.

    ``template(name)`` gives (ZATCA category, rate) of an Item Tax Template, as the XML reads them."""
    if not is_anchored(doc):
        return
    _check(doc)
    categories = {}
    for item in doc.items:
        category, rate = template(item.item_tax_template)
        rates, sums = categories.setdefault(category, (set(), [Decimal(0), Decimal(0)]))
        rates.add(Decimal(str(rate or 0)))
        sums[0] += _money(item.net_amount)
        sums[1] += _money(item.amount) - _money(item.net_amount)
    for rates, (net, vat) in categories.values():
        if len(rates) > 1:
            raise NotAnchorable("one VAT category holds two rates")
        _agrees(abs(net), rates.pop(), abs(vat))


def _check(doc):
    if not all(item.get("item_tax_template") for item in doc.items):
        raise NotAnchorable("every item of an invoice priced with VAT needs an Item Tax Template")
    if doc.get("custom_zatca_nominal_invoice") or doc.get("custom_advances_copy"):
        raise NotAnchorable("a nominal invoice, or one with an advance, is not priced with VAT")
    if _money(doc.get("discount_amount")):
        raise NotAnchorable("an invoice priced with VAT carries no discount on the whole document")
    if doc.get("currency") != "SAR":
        raise NotAnchorable("an invoice priced with VAT is in SAR only")
    net = sum((_money(item.net_amount) for item in doc.items), Decimal(0))
    vat = sum((_money(item.amount) for item in doc.items), Decimal(0)) - net
    if net != _money(doc.net_total) or vat != _money(doc.total_taxes_and_charges):
        raise NotAnchorable("the lines of the invoice do not add up to its net total and VAT")


def _agrees(net, rate, vat):
    if abs(vat - (net * rate / 100).quantize(CENT, rounding=ROUND_HALF_UP)) > CENT:
        raise NotAnchorable("the VAT in the books is more than one halala away from the rate")


def as_net(doc):
    """Turn the in-memory ``doc`` into a net invoice, in place, and return it. Unmarked: nothing is touched."""
    if not is_anchored(doc):
        return doc
    _check(doc)
    for item in doc.items:
        gross, net = _money(item.amount), _money(item.net_amount)
        item.flags.anchored_vat = abs(gross - net)
        item.amount = item.base_amount = float(net)
        # The XML writes the unit price at six decimals, so quantity x price gives the line back within a halala.
        item.rate = item.base_rate = float(net / Decimal(str(item.qty))) if item.qty else float(net)

    doc.flags.gross_anchored = True
    doc.total = doc.base_total = float(_money(doc.net_total))
    doc.discount_amount = doc.base_discount_amount = 0.0
    doc.custom_submit_line_item_discount_to_zatca = 0  # the price sent is the price paid
    for tax in doc.taxes:
        tax.included_in_print_rate = 0
    return doc


def line_vat(doc, item, worked_out):
    """The line's VAT: the books' on an anchored invoice, else ``worked_out`` as before."""
    return item.flags.anchored_vat if _marked(doc) else worked_out


def category_vat(doc, items, net, rate, worked_out):
    """A category's VAT: the books' (the sum of its ``items``) on an anchored invoice, else ``worked_out`` as before."""
    if not _marked(doc):
        return worked_out
    vat = sum((item.flags.anchored_vat for item in items), Decimal(0))
    _agrees(Decimal(str(net)), Decimal(str(rate)), vat)
    return vat


def _marked(doc):
    flags = getattr(doc, "flags", None)  # a POS Invoice, or an unmarked one: no flag
    return bool(flags and flags.get("gross_anchored"))
