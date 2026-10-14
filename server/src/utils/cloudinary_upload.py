from typing import NamedTuple

import cloudinary
import cloudinary.uploader
import cloudinary.exceptions
from fastapi import UploadFile

from src.config import settings
from src.utils.app_error import AppError, BadRequestError

cloudinary.config(
    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True,
)

IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
DOCUMENT_TYPES = IMAGE_TYPES | {"application/pdf"}
MAX_FILE_SIZE = 5 * 1024 * 1024


class UploadedFile(NamedTuple):
    url: str
    public_id: str


def validate_file(file: UploadFile, allowed_types: set[str]) -> None:
    if file.content_type not in allowed_types:
        raise BadRequestError(f"File type not allowed. Allowed types: {', '.join(sorted(allowed_types))}")
    if file.size is not None and file.size > MAX_FILE_SIZE:
        raise BadRequestError("File is too large (max 5 MB)")


def upload_file(file: UploadFile, folder: str, allowed_types: set[str]) -> UploadedFile:
    validate_file(file, allowed_types)
    try:
        result = cloudinary.uploader.upload(file.file, folder=f"carcare-ai/{folder}", resource_type="image")
    except cloudinary.exceptions.Error as e:
        raise AppError("File upload failed") from e
    return UploadedFile(url=result["secure_url"], public_id=result["public_id"])


def delete_file(public_id: str) -> None:
    try:
        cloudinary.uploader.destroy(public_id, resource_type="image")
    except cloudinary.exceptions.Error:
        pass
