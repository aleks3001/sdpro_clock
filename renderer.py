"""Pillow image renderer for 240x240 status dashboards."""

from __future__ import annotations

from datetime import datetime
import io
import os
from typing import Any

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    os.path.join(os.path.dirname(__file__), "fonts", "font.ttf"),
    "/usr/share/fonts/ttf-dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
]


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a TrueType font with Cyrillic support."""
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def render_dashboard_jpeg(
    title: str = "HOME ASSISTANT",
    accent_color: str = "#00E676",
    background_color: str = "#0D1117",
    show_time: bool = True,
    rows: list[dict[str, Any]] | None = None,
    footer: str = "",
    width: int = 240,
    height: int = 240,
    quality: int = 85,
) -> bytes:
    """Render a 240x240 dashboard card into JPEG bytes (runs in executor)."""
    img = Image.new("RGB", (width, height), background_color)
    draw = ImageDraw.Draw(img)

    font_title = _load_font(16)
    font_time = _load_font(28)
    font_label = _load_font(16)
    font_value = _load_font(20)
    font_footer = _load_font(14)

    # Top accent bar
    draw.rectangle([0, 0, width, 6], fill=accent_color)

    # Header title
    draw.text((12, 14), title[:22], fill="#8B949E", font=font_title)

    y_cursor = 38
    if show_time:
        now_str = datetime.now().strftime("%H:%M")
        draw.text((12, y_cursor), now_str, fill="#FFFFFF", font=font_time)
        y_cursor += 36

    # Divider line
    draw.line([(12, y_cursor), (width - 12, y_cursor)], fill="#21262D", width=2)
    y_cursor += 10

    # Sensor rows (up to 4 rows fit cleanly on 240x240)
    for row in (rows or [])[:4]:
        label = str(row.get("label", ""))[:14]
        value = str(row.get("value", ""))[:14]
        val_color = str(row.get("color", "#FFFFFF"))

        draw.text((12, y_cursor + 2), label, fill="#C9D1D9", font=font_label)
        bbox = draw.textbbox((0, 0), value, font=font_value)
        text_w = bbox[2] - bbox[0]
        draw.text((width - 12 - text_w, y_cursor), value, fill=val_color, font=font_value)
        y_cursor += 32

    # Optional bottom status badge
    if footer:
        draw.rounded_rectangle(
            [12, height - 34, width - 12, height - 8],
            radius=6,
            fill="#161B22",
            outline=accent_color,
            width=1,
        )
        bbox = draw.textbbox((0, 0), footer[:26], font=font_footer)
        text_w = bbox[2] - bbox[0]
        draw.text(
            ((width - text_w) // 2, height - 29),
            footer[:26],
            fill=accent_color,
            font=font_footer,
        )

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()
