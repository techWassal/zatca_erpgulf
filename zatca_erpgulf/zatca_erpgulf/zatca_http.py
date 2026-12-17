"""One way to call ZATCA (wassal fork; wassal-org/wassal-erp WE-30.17).

Upstream posted with timeout=300 and caught neither a refused connection nor a timeout: those are
`requests` exceptions, not the ValidationError / ValueError its callers handle. With ZATCA
unreachable, issuing a B2B invoice hung for more than two minutes, then failed as an unknown error
and the invoice was rolled back. Every other invoice of the company waited with it: the row holding
the hash chain stays locked until the call returns (chain.take).

`post` gives up after CONNECT seconds without a connection or READ seconds without a reply, and says
so with `ZatcaUnreachable`, a ValidationError: each caller's own handler then records
"Error: ..." on the invoice, which stays issued and is sent again (the half-hourly job, or by hand).
"""

import frappe
import requests

CONNECT, READ = 10, 30


class ZatcaUnreachable(frappe.ValidationError):
    """ZATCA gave no reply. It may still have received a document whose reply was lost."""


def post(url, **kwargs):
    kwargs["timeout"] = (CONNECT, READ)
    try:
        return requests.post(url, **kwargs)
    except requests.exceptions.RequestException as e:
        # The type only: the exception's text carries the address and the pool, not a reason.
        raise ZatcaUnreachable(f"ZATCA did not answer ({type(e).__name__})") from e
