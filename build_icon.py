"""Build the MellowDesk multi-resolution Windows icon from the source artwork."""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "mellow_icon_raw.png"
OUTPUT = ROOT / "assets" / "mellowdesk.ico"
ICON_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def make_icon() -> Path:
    if not SOURCE.is_file():
        raise FileNotFoundError(f"MellowDesk source artwork was not found: {SOURCE}")

    image = Image.open(SOURCE).convert("RGBA")
    alpha_bounds = image.getchannel("A").getbbox()
    if alpha_bounds is None:
        raise ValueError(f"Source artwork contains no visible pixels: {SOURCE}")

    left, top, right, bottom = alpha_bounds
    side = max(right - left, bottom - top)
    center_x = (left + right) / 2
    center_y = (top + bottom) / 2
    crop_left = round(center_x - side / 2)
    crop_top = round(center_y - side / 2)
    crop_box = (crop_left, crop_top, crop_left + side, crop_top + side)
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    source_crop = image.crop(crop_box)
    square.alpha_composite(source_crop)

    # Supersampling makes the final squircle edge smooth at the smallest ICO sizes.
    scale = 4
    mask_large = Image.new("L", (side * scale, side * scale), 0)
    mask_draw = ImageDraw.Draw(mask_large)
    radius = round(side * 0.32 * scale)
    mask_draw.rounded_rectangle(
        (0, 0, side * scale - 1, side * scale - 1), radius=radius, fill=255)
    mask = mask_large.resize((side, side), Image.Resampling.LANCZOS)
    square.putalpha(ImageChops.multiply(square.getchannel("A"), mask))

    # Keep a small safe area so downsampling does not bleed edge alpha into
    # the outermost pixels of the 16px taskbar icon.
    inset = round(side * 0.06)
    padded = Image.new("RGBA", (side + inset * 2, side + inset * 2), (0, 0, 0, 0))
    padded.alpha_composite(square, (inset, inset))

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    padded.save(OUTPUT, format="ICO", sizes=ICON_SIZES)
    return OUTPUT


if __name__ == "__main__":
    print(f"Created {make_icon()}")
