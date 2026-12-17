"""Helpers for saving uploads: EXIF orientation fix, capture date, dimensions."""
import logging
from datetime import datetime

from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

EXIF_DATETIME_ORIGINAL = 36867
EXIF_DATETIME = 306


def normalize_image(path):
    """Apply EXIF rotation in place (so face boxes match what browsers show).

    Returns (width, height, taken_at).
    """
    taken_at = None
    with Image.open(path) as img:
        img.load()
        exif = img.getexif()
        raw = None
        try:
            raw = exif.get_ifd(0x8769).get(EXIF_DATETIME_ORIGINAL)  # Exif sub-IFD
        except Exception:
            pass
        raw = raw or exif.get(EXIF_DATETIME)
        if raw:
            try:
                taken_at = datetime.strptime(str(raw).strip("\x00 "), "%Y:%m:%d %H:%M:%S")
            except ValueError:
                taken_at = None

        orientation = exif.get(0x0112, 1)
        fmt = img.format
        if orientation and orientation != 1:
            fixed = ImageOps.exif_transpose(img)
            save_kwargs = {"quality": 95} if fmt == "JPEG" else {}
            fixed.save(path, format=fmt, **save_kwargs)
            width, height = fixed.size
        else:
            width, height = img.size
    return width, height, taken_at


def face_thumbnail(path, box, size=256, margin=0.35):
    """Return a square JPEG crop around a face as a BytesIO."""
    import io

    with Image.open(path) as img:
        img = img.convert("RGB")
        x, y, w, h = (int(box.get(k) or 0) for k in ("x", "y", "w", "h"))
        side = int(max(w, h) * (1 + margin * 2)) or min(img.size)
        cx, cy = x + w // 2, y + h // 2
        left = max(cx - side // 2, 0)
        top = max(cy - side // 2, 0)
        right = min(left + side, img.width)
        bottom = min(top + side, img.height)
        crop = img.crop((left, top, right, bottom))
        crop.thumbnail((size, size))
        buf = io.BytesIO()
        crop.save(buf, format="JPEG", quality=88)
        buf.seek(0)
        return buf
