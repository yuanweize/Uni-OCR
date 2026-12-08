"""Offline image, PDF and token smoke tests with patched dependencies."""
import datetime
import io
import tempfile
import unittest
from pathlib import Path

import fitz
import jwt
from PIL import Image
from uniocr.processors.input import InputProcessor


class SecurityDependencyTests(unittest.TestCase):
    def test_image_roundtrip(self):
        image = Image.new("RGB", (8, 8), (12, 34, 56))
        output = io.BytesIO()
        image.save(output, format="PNG")
        with Image.open(io.BytesIO(output.getvalue())) as decoded:
            decoded.load()
            self.assertEqual(decoded.getpixel((0, 0)), (12, 34, 56))

    def test_pdf_rasterization(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.pdf"
            with fitz.open() as document:
                document.new_page(width=72, height=72)
                document.save(path)
            processor = InputProcessor()
            try:
                pages = processor.process(path)
                self.assertEqual(len(pages), 1)
                with Image.open(pages[0]) as image:
                    self.assertGreater(image.width, 0)
                    image.load()
            finally:
                processor.cleanup()

    def test_signed_and_expired_token(self):
        secret = "fixture-only-secret-key-at-least-32-characters"
        now = datetime.datetime.now(datetime.timezone.utc)
        valid = jwt.encode({"sub": "admin", "exp": now + datetime.timedelta(minutes=1)}, secret, algorithm="HS256")
        self.assertEqual(jwt.decode(valid, secret, algorithms=["HS256"])["sub"], "admin")
        expired = jwt.encode({"sub": "admin", "exp": now - datetime.timedelta(minutes=1)}, secret, algorithm="HS256")
        with self.assertRaises(jwt.ExpiredSignatureError):
            jwt.decode(expired, secret, algorithms=["HS256"])
