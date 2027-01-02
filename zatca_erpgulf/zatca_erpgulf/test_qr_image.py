"""Unit tests for qr_image.png (the same QR code as pyqrcode drew, drawn faster).

Plain unittest, no frappe import: runs under `bench run-tests --module
zatca_erpgulf.zatca_erpgulf.test_qr_image` and under `python -m unittest`.
"""

import base64
import importlib.util
import io
import pathlib
import random
import re
import unittest
from unittest import mock

from PIL import Image

from zatca_erpgulf.zatca_erpgulf import qr_image

HAS_ZXING = importlib.util.find_spec("zxingcpp") is not None


def texts():
    """Base64 texts around a phase-2 QR's length, the same ones every run."""
    rnd = random.Random(20270101)
    return [base64.b64encode(rnd.randbytes(n)).decode() for n in (40, 110, 250, 330, 331, 332, 400, 500)]


def modules(png, scale, border):
    """The black and white squares of a picture, without its border."""
    im = Image.open(io.BytesIO(png)).convert("L")
    n = im.width // scale
    assert im.size == (n * scale, n * scale)
    at = lambda x, y: im.getpixel((x * scale + scale // 2, y * scale + scale // 2)) < 128  # noqa: E731
    edge = [at(x, y) for x in range(n) for y in range(n) if min(x, y) < border or max(x, y) >= n - border]
    assert not any(edge), "the border is white"
    return [[at(x, y) for x in range(border, n - border)] for y in range(border, n - border)]


def mask_of(m):
    """The mask the symbol says it uses: format bits 12..10 (row 8, columns 2..4), un-XORed by 101."""
    return (m[8][2] << 2 | m[8][3] << 1 | m[8][4]) ^ 0b101


class TestPng(unittest.TestCase):
    @unittest.skipUnless(HAS_ZXING, "the bench has no zxing-cpp: pyqrcode draws")
    def test_every_module_is_the_one_pyqrcode_draws_for_that_mask(self):
        """The two libraries may choose another of the eight masks; for the SAME mask an independent encoder
        must give the same symbol, square by square."""
        from pyqrcode import create

        for text in texts():
            drawn = modules(qr_image.png(text), 8, 1)
            same_mask = create(text, error="L").builder.masks[mask_of(drawn)]
            self.assertEqual(drawn, [[c == 1 for c in row] for row in same_mask])

    def test_same_size_as_before(self):
        for text in texts():
            new, old = (Image.open(io.BytesIO(p)) for p in (qr_image.png(text), qr_image._slow(text, "L", 8, 1)))
            self.assertEqual(new.size, old.size)

    def test_without_zxing_pyqrcode_draws(self):
        text = texts()[3]
        with mock.patch.dict("sys.modules", {"zxingcpp": None}):
            self.assertEqual(qr_image.png(text), qr_image._slow(text, "L", 8, 1))

    def test_no_signer_draws_its_own(self):
        """utils.py draws a link for a print format, not an invoice's code: left as upstream wrote it."""
        here = pathlib.Path(qr_image.__file__).parent
        own = [p.name for p in here.glob("*.py") if p.name not in ("qr_image.py", "test_qr_image.py", "utils.py")
               and re.search(r"^\s*(from|import) pyqrcode", p.read_text(encoding="utf-8"), re.M)]
        self.assertEqual(own, [])


if __name__ == "__main__":
    unittest.main()
