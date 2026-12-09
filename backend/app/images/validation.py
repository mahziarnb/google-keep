"""Upload checks shared by profile and note images (NFR-005, design document 4.10).

In order, before anything is stored:
1. size: empty files are refused (422 INVALID_IMAGE); more than 5 MB is
   413 FILE_TOO_LARGE (the body itself is already capped while it streams
   in, app/core/body_limit.py);
2. the real type comes from the first bytes of the file (magic bytes); the
   client's Content-Type header and file name are ignored;
3. the type must be allowed for the destination (profile: JPEG and PNG only),
   otherwise 422 UNSUPPORTED_IMAGE_TYPE;
4. Pillow opens the file without decoding the pixels; a file it cannot open,
   or whose format differs from the signature, is 422 INVALID_IMAGE.
"""

import warnings
from dataclasses import dataclass
from io import BytesIO
from typing import Literal

from PIL import Image, UnidentifiedImageError

from app.core.body_limit import FILE_LIMIT_BYTES
from app.core.errors import AppError

ImageType = Literal["image/jpeg", "image/png", "image/webp"]

# Largest input side (BR-010). Pillow refuses bigger images itself too.
MAX_INPUT_SIDE = 4096
Image.MAX_IMAGE_PIXELS = MAX_INPUT_SIDE * MAX_INPUT_SIDE

_PILLOW_FORMAT: dict[ImageType, str] = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}


@dataclass(frozen=True)
class CheckedImage:
    data: bytes
    mime_type: ImageType
    width: int
    height: int


def sniff(data: bytes) -> ImageType | None:
    """The image type from the file's signature, or None."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def check_image(data: bytes, allowed: frozenset[ImageType]) -> CheckedImage:
    if not data:
        raise AppError(422, "INVALID_IMAGE", {"reason": "empty"})
    if len(data) > FILE_LIMIT_BYTES:
        raise AppError(413, "FILE_TOO_LARGE")
    mime_type = sniff(data)
    if mime_type is None or mime_type not in allowed:
        raise AppError(422, "UNSUPPORTED_IMAGE_TYPE")
    try:
        # open() reads only the header; the pixels are not decoded here.
        with warnings.catch_warnings():
            # Sizes just over the limit only warn; the caller checks them.
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            image = Image.open(BytesIO(data))
        with image:
            image_format = image.format
            width, height = image.size
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise AppError(422, "INVALID_IMAGE") from exc
    if image_format != _PILLOW_FORMAT[mime_type]:
        raise AppError(422, "INVALID_IMAGE")
    return CheckedImage(data, mime_type, width, height)
