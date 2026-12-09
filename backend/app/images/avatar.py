"""Profile picture processing (FR-014, BR-010, NFR-005, design document 4.8).

The client crops the picture to a square (FR-014 step 1); the server:
* accepts JPEG and PNG only, up to 5 MB (app.images.validation);
* reads the size from the header before decoding: more than 4096 x 4096 is
  422 IMAGE_DIMENSIONS_TOO_LARGE, a non-square image 422 IMAGE_NOT_SQUARE;
* decodes, shrinks to at most 512 x 512 and saves again in the same format.
  Saving only the pixels drops EXIF and every other metadata block; JPEG
  orientation is applied first, so the picture still looks the same.

Decoding is CPU work, so the endpoint runs process_avatar in a thread.
"""

from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageOps

from app.core.errors import AppError
from app.images.validation import MAX_INPUT_SIDE, ImageType, check_image

AVATAR_TYPES: frozenset[ImageType] = frozenset({"image/jpeg", "image/png"})
AVATAR_SIDE = 512
EXTENSION: dict[ImageType, str] = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


@dataclass(frozen=True)
class Avatar:
    data: bytes
    mime_type: ImageType
    extension: str


def process_avatar(data: bytes) -> Avatar:
    checked = check_image(data, AVATAR_TYPES)
    if checked.width > MAX_INPUT_SIDE or checked.height > MAX_INPUT_SIDE:
        raise AppError(422, "IMAGE_DIMENSIONS_TOO_LARGE", {"max": MAX_INPUT_SIDE})
    if checked.width != checked.height:
        raise AppError(422, "IMAGE_NOT_SQUARE")

    try:
        with Image.open(BytesIO(data)) as source:
            source.load()
            image = ImageOps.exif_transpose(source)
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise AppError(422, "INVALID_IMAGE") from exc

    if image.mode == "P":
        # A palette is not copied by paste(); work in RGBA instead.
        image = image.convert("RGBA")
    if image.width > AVATAR_SIDE:
        image = image.resize((AVATAR_SIDE, AVATAR_SIDE), Image.Resampling.LANCZOS)

    # A fresh image holds pixels only: no EXIF, ICC or text chunks survive.
    clean = Image.new(image.mode, image.size)
    clean.paste(image)
    out = BytesIO()
    if checked.mime_type == "image/jpeg":
        if clean.mode not in ("RGB", "L"):
            clean = clean.convert("RGB")
        clean.save(out, format="JPEG", quality=88, optimize=True)
    else:
        if clean.mode not in ("RGB", "RGBA", "L", "LA"):
            clean = clean.convert("RGBA")
        clean.save(out, format="PNG", optimize=True)
    return Avatar(out.getvalue(), checked.mime_type, EXTENSION[checked.mime_type])
