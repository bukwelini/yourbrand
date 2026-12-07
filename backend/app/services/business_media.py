import re
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
_LOCAL_IMAGE_PATH = re.compile(r"/media/([a-f0-9]{32}\.(?:jpg|png|webp))\Z")


def _image_extension(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


async def store_business_image(upload: UploadFile) -> str:
    try:
        image_data = await upload.read(MAX_IMAGE_SIZE_BYTES + 1)
    finally:
        await upload.close()

    if len(image_data) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Image must be 5 MB or smaller.",
        )

    extension = _image_extension(image_data)
    if extension is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Upload a JPEG, PNG, or WebP image.",
        )

    settings.media_dir.mkdir(parents=True, exist_ok=True)
    path = settings.media_dir / f"{uuid4().hex}{extension}"
    path.write_bytes(image_data)
    return f"/media/{path.name}"


def delete_stored_business_image(image_url: str) -> None:
    match = _LOCAL_IMAGE_PATH.fullmatch(image_url)
    if match is None:
        return
    (settings.media_dir / match.group(1)).unlink(missing_ok=True)
