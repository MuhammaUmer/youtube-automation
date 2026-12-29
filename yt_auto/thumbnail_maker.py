"""Thumbnail maker (PIL): vintage parchment or dark dramatic style,
2-5 huge bold words, mobile-readable, proofread before save.
No BBC/Epic History logo copy, ever."""
from __future__ import annotations
from pathlib import Path

STYLES = {
    "vintage": {"bg": (232, 220, 192), "fg": (30, 25, 18), "accent": (150, 40, 30)},
    "dark": {"bg": (18, 16, 22), "fg": (245, 240, 230), "accent": (220, 170, 60)},
}


class ThumbnailMaker:
    def __init__(self, size: tuple[int, int] = (1280, 720)):
        self.size = size

    def make(self, text: str, out_path: str | Path,
             style: str = "vintage", bg_image: str | Path | None = None) -> Path:
        words = text.upper().split()
        if not (2 <= len(words) <= 5):
            raise ValueError("thumbnail text must be 2-5 words")
        from PIL import Image, ImageDraw, ImageFont  # lazy, optional dep
        s = STYLES.get(style, STYLES["vintage"])
        if bg_image and Path(bg_image).exists():
            img = Image.open(bg_image).convert("RGB").resize(self.size)
        else:
            img = Image.new("RGB", self.size, s["bg"])
        d = ImageDraw.Draw(img)
        # accent bar + stacked huge words, auto-fit
        d.rectangle([0, self.size[1] - 26, self.size[0], self.size[1]],
                    fill=s["accent"])
        font_size = 190
        while font_size > 40:
            font = self._font(font_size)
            if all(d.textlength(w, font=font) < self.size[0] - 120 for w in words):
                break
            font_size -= 10
        line_h = font_size + 18
        y = (self.size[1] - line_h * len(words)) // 2
        for w in words:
            x = (self.size[0] - d.textlength(w, font=font)) // 2
            d.text((x + 4, y + 4), w, font=font, fill=s["accent"])   # shadow
            d.text((x, y), w, font=font, fill=s["fg"])
            y += line_h
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        img.save(out, quality=90)
        if out.stat().st_size > 2_000_000:
            img.save(out, quality=70)
        return out

    @staticmethod
    def _font(size: int):
        from PIL import ImageFont
        for name in ("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "arialbd.ttf"):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        return ImageFont.load_default()
