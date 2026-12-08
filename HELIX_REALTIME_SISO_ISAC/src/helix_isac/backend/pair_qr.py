"""Produce a local QR PNG using the system libqrencode and Pillow."""
import ctypes
import io

from PIL import Image, ImageOps


class _Code(ctypes.Structure):
    _fields_ = [('version', ctypes.c_int), ('width', ctypes.c_int),
                ('data', ctypes.POINTER(ctypes.c_ubyte))]


def png(url):
    lib = ctypes.CDLL('libqrencode.so.4')
    lib.QRcode_encodeString8bit.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
    lib.QRcode_encodeString8bit.restype = ctypes.POINTER(_Code)
    lib.QRcode_free.argtypes = [ctypes.POINTER(_Code)]
    lib.QRcode_free.restype = None
    code = lib.QRcode_encodeString8bit(url.encode('ascii'), 0, 1)
    if not code:
        raise ValueError('QR encoding failed')
    try:
        size = code.contents.width
        pixels = bytes(0 if v & 1 else 255 for v in code.contents.data[:size * size])
    finally:
        lib.QRcode_free(code)
    bitmap = ImageOps.expand(Image.frombytes('L', (size, size), pixels), 4, fill=255)
    output = io.BytesIO()
    bitmap.resize((bitmap.width * 5, bitmap.height * 5), Image.Resampling.NEAREST).save(output, 'PNG')
    return output.getvalue()
