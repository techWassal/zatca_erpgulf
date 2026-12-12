"""techWassal rule Z-POS-1: a Sales Invoice made by POS consolidation is never sent to ZATCA.

ERPNext's POS Closing Entry merges submitted POS Invoices into Sales Invoices (one per
customer group) and credit notes, through POS Invoice Merge Log, and marks each with
``is_consolidated = 1`` (erpnext/accounts/doctype/pos_invoice_merge_log). Every POS
Invoice was already signed, chained (PIH) and reported to ZATCA on its own submit
(pos_sign.zatca_background_on_submit). Signing the merged invoice again would report the
same sales twice and advance the hash chain on a document no customer holds.

So every Sales Invoice ZATCA path (before_submit validation, on_submit, the manual send,
the scheduler) returns early for it, and on_submit records the status CONSOLIDATED_STATUS
so the resend scheduler, which picks "Not Submitted", never selects it.

Kept free of any frappe import so it can be unit-tested without a bench.
(wassal-erp D-WE-215, TDD 15 §2.1.)
"""

CONSOLIDATED_STATUS = "Consolidated - POS invoices reported"


def is_consolidated_invoice(doc):
    """True for a Sales Invoice (or credit note) that POS consolidation created.

    ``doc`` may be a frappe Document or a plain dict; only ``.get`` is used. A POS Invoice
    is never "consolidated" in this sense: it is the document ZATCA receives.
    """
    if doc is None:
        return False
    if doc.get("doctype") not in (None, "Sales Invoice"):
        return False
    return bool(doc.get("is_consolidated"))
