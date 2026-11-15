"""techWassal rule Z-8: invoices migrated from another system are never sent to ZATCA.

Kept free of any frappe import so it can be unit-tested without a bench.
"""


def is_migrated_invoice(doc):
    """Return True when ``doc`` is an invoice migrated from another system.

    Rule Z-8 (techWassal): an invoice migrated from another system was already
    reported to ZATCA by that system and must never be sent again. Every ZATCA
    path (before_submit validation, on_submit reporting/clearance, the manual
    "send to ZATCA" buttons, and the scheduler that resends pending invoices)
    returns early for such an invoice: no ZATCA call, no ZATCA-specific
    validation error, and no ZATCA status written.

    An invoice counts as migrated when either:
      * ``is_opening == "Yes"`` (ERPNext opening invoice), or
      * ``custom_wassal_migrated`` is truthy (custom field created by the
        wassal_erp app; ``doc.get`` returns None while it does not exist).

    ``doc`` may be a frappe Document or a plain dict; only ``.get`` is used.
    A return/credit note is judged on its own fields only: a new credit note
    issued against a migrated invoice is NOT itself migrated.
    """
    if doc is None:
        return False
    return doc.get("is_opening") == "Yes" or bool(doc.get("custom_wassal_migrated"))
