import os
from io import BytesIO
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from PIL import Image, ImageOps


def validate_image(file):
    if file.size > 5 * 1024**2:
        raise ValidationError("Image exceeds 5 MB")
    try:
        file.seek(0)
        with Image.open(file) as im:
            if (
                im.format not in ("JPEG", "PNG", "WEBP")
                or im.width * im.height > 16000000
            ):
                raise ValidationError("Use JPEG, PNG or WebP up to 16 MP")
            im.load()
    except (OSError, Image.DecompressionBombError):
        raise ValidationError("Invalid image")
    finally:
        file.seek(0)


class Images(FileSystemStorage):
    def _save(self, name, content):
        validate_image(content)
        stream = BytesIO()
        with Image.open(content) as im:
            image = ImageOps.exif_transpose(im)
            image.thumbnail((1600, 1600))
            image.convert("RGB").save(stream, format="JPEG", quality=90)
        path = name.split("/")[0] + "/" + uuid4().hex + ".jpg"
        if os.getenv("CLOUDINARY_URL"):
            import cloudinary.uploader

            return cloudinary.uploader.upload(
                stream.getvalue(), folder="shopsphere", secure=True
            )["secure_url"]
        return super()._save(path, ContentFile(stream.getvalue()))

    def url(self, name):
        return name if name.startswith("https://") else super().url(name)
