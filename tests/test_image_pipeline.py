import tempfile
import unittest
from pathlib import Path

from PIL import Image

from bonsai_app.image_processing import (
    create_trunk_cutout,
    paint_round_brush,
)


class ImagePipelineTests(unittest.TestCase):
    def test_round_brush_paints_a_circle_with_a_continuous_round_stroke(self) -> None:
        mask = Image.new("L", (100, 100), 0)

        paint_round_brush(mask, (20, 50), (80, 50), diameter=20, value=255)

        self.assertEqual(mask.getpixel((20, 50)), 255)
        self.assertEqual(mask.getpixel((80, 50)), 255)
        self.assertEqual(mask.getpixel((50, 50)), 255)
        self.assertEqual(mask.getpixel((20, 40)), 255)
        self.assertEqual(mask.getpixel((20, 41)), 255)
        self.assertEqual(mask.getpixel((20, 39)), 0)

    def test_cutout_preserves_source_color_and_applies_transparency(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            source = folder / "source.png"
            mask = Image.new("L", (8, 8), 0)
            mask.putpixel((3, 4), 255)
            Image.new("RGB", (8, 8), (92, 48, 21)).save(source)

            output = create_trunk_cutout(source, mask, folder / "trunk.png")

            with Image.open(output) as result:
                self.assertEqual(result.mode, "RGBA")
                self.assertEqual(result.getpixel((3, 4)), (92, 48, 21, 255))
                self.assertEqual(result.getpixel((0, 0)), (92, 48, 21, 0))

    def test_cutout_does_not_make_transparent_source_pixels_opaque(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            source = folder / "source.png"
            source_image = Image.new("RGBA", (2, 2), (92, 48, 21, 0))
            source_image.putpixel((1, 1), (92, 48, 21, 128))
            source_image.save(source)
            mask = Image.new("L", (2, 2), 255)

            output = create_trunk_cutout(source, mask, folder / "trunk.png")

            with Image.open(output) as result:
                self.assertEqual(result.getpixel((0, 0))[3], 0)
                self.assertEqual(result.getpixel((1, 1))[3], 128)


if __name__ == "__main__":
    unittest.main()
