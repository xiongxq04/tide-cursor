"""Windows single-resolution cursor resources. Each frame is a complete CUR."""
import struct
from ctypes import (WinDLL, WinError, byref, c_int, c_uint, c_void_p, c_wchar_p,
                    Structure, get_last_error)
from pathlib import Path

from PySide6.QtGui import QImage


def encode_cur(image, hotspot):
    n = image.width()
    if n != image.height() or n not in (32, 48) or not all(0 <= p < n for p in hotspot):
        raise ValueError("Invalid cursor geometry")
    image = image.convertToFormat(QImage.Format.Format_ARGB32)
    bgra = bytes(image.constBits())
    stride = (n + 31) // 32 * 4
    pixels, mask = bytearray(), bytearray()
    for y in reversed(range(n)):
        row = bgra[y*n*4:(y+1)*n*4]
        pixels.extend(row)
        bits = bytearray(stride)
        for x, alpha in enumerate(row[3::4]):
            if not alpha:
                bits[x//8] |= 128 >> (x % 8)
        mask.extend(bits)
    dib = struct.pack("<IiiHH6I", 40, n, 2*n, 1, 32, 0, len(pixels), 0, 0, 0, 0)
    data = dib + pixels + mask
    return struct.pack("<HHHBBBBHHII", 0, 2, 1, n, n, 0, 0, *hotspot, len(data), 22) + data


def chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + bytes(len(data) % 2)


def encode_ani(frames, ticks):
    if not frames or ticks <= 0 or any(f[:22] != frames[0][:22] for f in frames):
        raise ValueError("Mismatched frames or invalid duration")
    count = len(frames)
    header = struct.pack("<9I", 36, count, count, 0, 0, 32, 1, ticks, 1)
    icons = b"".join(chunk(b"icon", cur) for cur in frames)
    return chunk(b"RIFF", b"ACON" + chunk(b"anih", header) + chunk(b"LIST", b"fram" + icons))


class IconInfo(Structure):
    _fields_ = [("icon", c_int), ("x", c_uint), ("y", c_uint),
                ("mask", c_void_p), ("color", c_void_p)]


class Bitmap(Structure):
    _fields_ = [("kind", c_int), ("width", c_int), ("height", c_int), ("stride", c_int),
                ("format", c_uint), ("data", c_void_p)]


user = WinDLL("user32", use_last_error=True)
gdi = WinDLL("gdi32", use_last_error=True)


def api(fn, result, *args):
    fn.argtypes, fn.restype = args, result
    return fn


load_image = api(user.LoadImageW, c_void_p, c_void_p, c_wchar_p, c_uint, c_int, c_int, c_uint)
load_system = api(user.LoadCursorW, c_void_p, c_void_p, c_void_p)
set_cursor = api(user.SetCursor, c_void_p, c_void_p)
get_cursor = api(user.GetCursor, c_void_p)
destroy = api(user.DestroyCursor, c_int, c_void_p)
_get_info = api(user.GetIconInfo, c_int, c_void_p, c_void_p)
_get_bitmap = api(gdi.GetObjectW, c_int, c_void_p, c_int, c_void_p)
_delete = api(gdi.DeleteObject, c_int, c_void_p)


def load(path: Path, size):
    handle = load_image(None, str(path.resolve()), 2, size, size, 0x10)
    if not handle:
        raise WinError(get_last_error())
    return handle


def geometry(handle):
    info, bitmap = IconInfo(), Bitmap()
    if not _get_info(handle, byref(info)):
        raise WinError(get_last_error())
    try:
        if not _get_bitmap(info.color, 32, byref(bitmap)):
            raise WinError(get_last_error())
        return bitmap.width, bitmap.height, info.x, info.y
    finally:
        for obj in (info.mask, info.color):
            if obj:
                _delete(obj)
