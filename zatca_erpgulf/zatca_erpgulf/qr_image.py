"""The picture of an invoice's QR code.

pyqrcode (Frappe's own) is pure Python and tries the eight masks one by one: it was the largest
part of signing a receipt (techWassal/wassal-erp, TDD 23 §5.5). zxing-cpp draws the same symbol
(same text, error level L, size and border) in C++, about forty times faster. It is used where the
bench has it, as Wassal ERP's image does; anywhere else pyqrcode draws, as before.
"""

import io

SCALE = 8  # pixels to a module
BORDER = 1  # white modules around it, as the app has always drawn


def png(text, error="L", scale=SCALE, border=BORDER):
    """`text` as a QR code, PNG bytes."""
    try:
        import zxingcpp
        from PIL import Image
    except ImportError:
        return _slow(text, error, scale, border)
    code = zxingcpp.create_barcode(text, zxingcpp.BarcodeFormat.QRCode, ec_level=error)
    modules = memoryview(code.to_image(scale=1, add_quiet_zones=False))
    size = modules.shape[0]
    page = Image.new("L", (size + 2 * border, size + 2 * border), 255)
    page.paste(Image.frombytes("L", (size, size), bytes(modules)), (border, border))
    side = page.width * scale
    page = page.resize((side, side), Image.Resampling.NEAREST).convert("1", dither=Image.Dither.NONE)
    out = io.BytesIO()
    page.save(out, "PNG")
    return out.getvalue()


def _slow(text, error, scale, border):
    from pyqrcode import create

    out = io.BytesIO()
    create(text, error=error).png(out, scale=scale, quiet_zone=border)
    return out.getvalue()
