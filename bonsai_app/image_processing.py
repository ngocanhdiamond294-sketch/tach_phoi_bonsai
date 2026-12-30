from math import ceil
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


def crop_image_region(
    image: Image.Image,
    box: tuple[int, int, int, int],
) -> Image.Image:
    """Return a cropped copy, rejecting empty or out-of-bounds crop coordinates."""
    left, top, right, bottom = box
    if (
        left < 0
        or top < 0
        or right > image.width
        or bottom > image.height
        or right <= left
        or bottom <= top
    ):
        raise ValueError("Crop region must be non-empty and inside the image.")
    return image.crop(box)


def paint_round_brush(
    mask: Image.Image,
    start: tuple[float, float],
    end: tuple[float, float],
    diameter: int,
    value: int,
) -> None:
    """Paint a continuous stroke with circular caps onto a grayscale mask."""
    if mask.mode != "L":
        raise ValueError("Brush mask must use grayscale mode (L).")
    if diameter < 1:
        raise ValueError("Brush diameter must be at least one pixel.")
    if not 0 <= value <= 255:
        raise ValueError("Brush value must be between 0 and 255.")

    start_x, start_y = start
    end_x, end_y = end
    radius = diameter / 2
    distance = ((end_x - start_x) ** 2 + (end_y - start_y) ** 2) ** 0.5
    steps = max(1, int(ceil(distance / max(radius / 2, 1))))
    draw = ImageDraw.Draw(mask)
    for step in range(steps + 1):
        fraction = step / steps
        center_x = round(start_x + (end_x - start_x) * fraction)
        center_y = round(start_y + (end_y - start_y) * fraction)
        draw.ellipse(
            (
                center_x - radius,
                center_y - radius,
                center_x + radius,
                center_y + radius,
            ),
            fill=value,
        )


def create_trunk_cutout(
    source_input: str | Path | Image.Image,
    mask_input: str | Path | Image.Image,
    output_path: str | Path,
) -> Path:
    """Apply a user-painted keep mask to the source image and save an RGBA cutout."""
    output_path = Path(output_path)

    if isinstance(source_input, Image.Image):
        image = source_input.convert("RGBA")
    else:
        with Image.open(source_input) as source:
            image = source.convert("RGBA")
    if isinstance(mask_input, Image.Image):
        alpha = mask_input.convert("L")
    else:
        with Image.open(mask_input) as mask:
            alpha = mask.convert("L")

    if image.size != alpha.size:
        raise ValueError(
            f"Mask dimensions {alpha.size} do not match source dimensions {image.size}."
        )

    original_alpha = image.getchannel("A")
    image.putalpha(ImageChops.multiply(original_alpha, alpha))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, format="PNG")
    return output_path
