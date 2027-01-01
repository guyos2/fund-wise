"""מייצר את כל קובצי האייקון של גמלע Wise ממקור אחד: הצורות שמוגדרות כאן.

האייקון: ארבע עמודות על ריבוע כחול כהה, ואחת מהן זהובה ובולטת. כלומר הקופה שלך מול
קבוצת ההשוואה.

הרצה (צריך Pillow):  pip install pillow && python tools/icons/make_icons.py

מה נוצר:
- tools/icons/gemelwise.png   קיצור הדרך ב-Linux
- tools/icons/gemelwise.ico   קיצור הדרך ב-Windows
- tools/icons/gemelwise.icns  היישום ב-Mac (עם השוליים שמקובלים באייקונים של macOS)
- favicon.svg ו-apple-touch-icon.png, גם ב-frontend/public (האפליקציה) וגם ב-docs (עמוד הבית)
- docs/brand/  העמודות בלבד, בלי הרקע ועם רקע שקוף, להטמעה באתרים אחרים. ה-SVG חתוך צמוד
  לעמודות, וה-PNG ריבועי. גרסת on-dark מיועדת לרקע כהה: העמודות האפורות בה בהירות יותר.

את אותן עמודות, בלי הרקע, מציירים גם בלוגו שבכותרות: frontend/src/LogoMark.jsx
ו-docs/index.html. מי שמשנה כאן את הצורה צריך לעדכן גם אותם.
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

# הכול ביחידות של ריבוע 120x120.
GRID = 120
RADIUS = 27
BG_TOP, BG_BOTTOM = "#1e293b", "#0f172a"  # slate-800 -> slate-900
GRAY, GOLD = "#475569", "#fbbf24"  # slate-600, amber-400
BAR_W, BAR_R = 14, 4
# (x, y, גובה, צבע). העמודות ממורכזות בריבוע. העמודה שליד הזהובה כמעט בגובה שלה, בכוונה:
# זהובה גבוהה לבד באמצע, בין שתי עמודות נמוכות, נראית כמו אצבע משולשת.
BARS = [
    (23, 61, 32, GRAY),
    (43, 37, 56, GRAY),
    (63, 27, 66, GOLD),
    (83, 49, 44, GRAY),
]


def _hex(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def draw(size, inset=0.0, rounded=True):
    """מצייר את האייקון בגודל size. inset הוא חלק השוליים השקופים מכל צד (macOS)."""
    ss = 4  # ציור בגודל כפול 4 והקטנה, לקצוות חלקים
    big = size * ss
    off = round(big * inset)
    side = big - 2 * off
    k = side / GRID

    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))

    top, bottom = _hex(BG_TOP), _hex(BG_BOTTOM)
    grad = Image.new("RGBA", (side, side))
    gd = ImageDraw.Draw(grad)
    for y in range(side):
        t = y / max(side - 1, 1)
        gd.line([(0, y), (side, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)) + (255,))
    mask = Image.new("L", (side, side), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, side - 1, side - 1], radius=RADIUS * k if rounded else 0, fill=255)
    img.paste(grad, (off, off), mask)

    d = ImageDraw.Draw(img)
    for x, y, h, color in BARS:
        d.rounded_rectangle(
            [off + x * k, off + y * k, off + (x + BAR_W) * k, off + (y + h) * k],
            radius=BAR_R * k, fill=color)
    return img.resize((size, size), Image.LANCZOS)


# העמודות האפורות לרקע כהה: slate-400, כי slate-600 כמעט נעלם על שחור.
GRAY_ON_DARK = "#94a3b8"


def _bar_colors(gray):
    return [(x, y, h, gray if c == GRAY else c) for x, y, h, c in BARS]


def bars_svg(gray=GRAY):
    """העמודות בלבד, בלי רקע. ה-viewBox צמוד לעמודות."""
    x0, y0 = min(b[0] for b in BARS), min(b[1] for b in BARS)
    x1 = max(b[0] for b in BARS) + BAR_W
    y1 = max(b[1] + b[2] for b in BARS)
    bars = "".join(
        f'<rect x="{x}" y="{y}" width="{BAR_W}" height="{h}" rx="{BAR_R}" fill="{c}"/>'
        for x, y, h, c in _bar_colors(gray))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1 - x0} {y1 - y0}" '
            f'role="img" aria-label="גמלע Wise">{bars}</svg>\n')


def draw_bars(size, gray=GRAY):
    """העמודות בלבד על רקע שקוף, בריבוע 20..100 של הרשת (העמודות ממורכזות בו)."""
    ss = 4
    big = size * ss
    lo, side = 20, 80
    k = big / side
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for x, y, h, color in _bar_colors(gray):
        d.rounded_rectangle([(x - lo) * k, (y - lo) * k, (x - lo + BAR_W) * k, (y - lo + h) * k],
                            radius=BAR_R * k, fill=color)
    return img.resize((size, size), Image.LANCZOS)


def svg(rounded=True):
    rx = f' rx="{RADIUS}"' if rounded else ""
    bars = "".join(
        f'<rect x="{x}" y="{y}" width="{BAR_W}" height="{h}" rx="{BAR_R}" fill="{c}"/>' for x, y, h, c in BARS)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {GRID} {GRID}">'
        f'<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{BG_TOP}"/><stop offset="1" stop-color="{BG_BOTTOM}"/>'
        f'</linearGradient></defs>'
        f'<rect width="{GRID}" height="{GRID}"{rx} fill="url(#bg)"/>{bars}</svg>\n'
    )


def main():
    # Linux ו-Windows: ריבוע מעוגל כמעט עד הקצה.
    draw(256, inset=0.03).save(os.path.join(HERE, "gemelwise.png"))
    ico_sizes = [16, 24, 32, 48, 64, 128, 256]
    frames = [draw(s, inset=0.03 if s >= 48 else 0.0) for s in ico_sizes]
    frames[-1].save(os.path.join(HERE, "gemelwise.ico"), sizes=[(s, s) for s in ico_sizes],
                    append_images=frames[:-1])
    # macOS: הריבוע תופס 824 מתוך 1024, לפי הרשת של אייקוני macOS.
    mac = draw(1024, inset=100 / 1024)
    mac.save(os.path.join(HERE, "gemelwise.icns"),
             append_images=[draw(s, inset=100 / 1024) for s in (16, 32, 64, 128, 256, 512)])

    # דפדפן: favicon וקטורי, ואייקון למסך הבית באייפון (בלי עיגול, iOS מעגל לבד).
    for folder in (os.path.join(ROOT, "frontend", "public"), os.path.join(ROOT, "docs")):
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "favicon.svg"), "w", encoding="utf-8") as f:
            f.write(svg())
        draw(180, rounded=False).save(os.path.join(folder, "apple-touch-icon.png"))

    # להטמעה באתרים אחרים: העמודות בלבד, על רקע שקוף.
    brand = os.path.join(ROOT, "docs", "brand")
    os.makedirs(brand, exist_ok=True)
    for name, gray in (("gemelwise-bars", GRAY), ("gemelwise-bars-on-dark", GRAY_ON_DARK)):
        with open(os.path.join(brand, f"{name}.svg"), "w", encoding="utf-8") as f:
            f.write(bars_svg(gray))
        for size in (128, 512):
            draw_bars(size, gray).save(os.path.join(brand, f"{name}-{size}.png"))


if __name__ == "__main__":
    main()
