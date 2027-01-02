"""The public key of an EGS, kept beside its certificate (wassal fork).

Upstream worked the key out of the certificate again for EVERY invoice, saved the whole Company or ZATCA Multiple
Setting with it, and committed. The key changes only with the certificate. That save and that commit cost two things,
both when two invoices of one EGS are signed at the same moment:

- The second invoice waits in `chain.take` for the first one. Its transaction reads the holder as it was before that
  wait, so its save was refused (TimestampMismatchError) and the invoice went out without its QR: 8 of 633 till receipts
  in one load run on wassal-erp staging and 5 of 630 in another (runs 52856743817 and 53097139539).
- The commit came between `chain.take` and `chain.advance`, so it released the lock that `take` holds until the chain
  has moved. Another invoice could then take the same previous hash (PIH).

So the key is written only when it is another one, only that field, and in the signing transaction. The reader,
`extract_public_key_data`, runs next in the same transaction and sees it.
"""

FIELD = "custom_public_key"


def store(holder_doc, pem: str) -> bool:
    """Write `pem` on the holder when it is not the key already there. True when written."""
    if (holder_doc.get(FIELD) or "").strip() == pem.strip():
        return False
    holder_doc.db_set(FIELD, pem, update_modified=False, notify=False, commit=False)
    return True
