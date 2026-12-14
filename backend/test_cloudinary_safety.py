import io
import unittest
from unittest.mock import AsyncMock, patch

from fastapi import UploadFile
from PIL import Image

from app.core.cloudinary_storage import is_project_asset, validate_image


class CloudinarySafetyTests(unittest.TestCase):
    def make_upload(self, image_format="PNG") -> UploadFile:
        buffer = io.BytesIO()
        Image.new("RGB", (20, 20), (255, 0, 0)).save(
            buffer,
            format=image_format,
        )
        buffer.seek(0)
        return UploadFile(
            filename=f"test.{image_format.lower()}",
            file=buffer,
            headers={"content-type": f"image/{image_format.lower()}"},
        )

    def test_valid_png_content_is_accepted(self):
        validate_image(self.make_upload("PNG"))

    def test_invalid_image_content_is_rejected(self):
        upload = UploadFile(
            filename="fake.png",
            file=io.BytesIO(b"not an image"),
            headers={"content-type": "image/png"},
        )
        from fastapi import HTTPException

        with self.assertRaises(HTTPException) as context:
            validate_image(upload)
        self.assertEqual(context.exception.status_code, 400)

    def test_public_id_is_project_owned(self):
        self.assertTrue(
            is_project_asset(
                "portfolio/projects/project-42-abc123",
                42,
            )
        )
        self.assertFalse(
            is_project_asset(
                "portfolio/projects/project-99-abc123",
                42,
            )
        )


if __name__ == "__main__":
    unittest.main()
