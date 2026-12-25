"""Generate all Stack Forge OS artwork from logo-parts.json.

Usage: pip install cairosvg opencv-python-headless numpy
       python3 os/branding/make_art.py
Output goes to os/base-image/files/, which the Containerfile copies into the OS.
"""
import json
import pathlib

import cairosvg
import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "base-image" / "files" / "usr" / "share"
LOGO = json.loads((HERE / "logo-parts.json").read_text())
ORANGE, WHITE, NAVY = "#FB5A0B", "#EEF3FB", "#0B1322"
LEFT, TOP, RIGHT, BOTTOM = 246, 320, LOGO["right"], 754


def icon(ink=WHITE):
    bars = "".join(f'<path fill="{ORANGE}" d="{b["edge"]}"/><path fill="{ink}" d="{b["front"]}"/>' for b in LOGO["bars"])
    return bars + anvil(ink)


def anvil(ink=WHITE):
    return f'<path fill="{ORANGE}" d="{LOGO["anvil_edge"]}"/><path fill="{ink}" d="{LOGO["anvil"]}"/>'


def words(ink=WHITE):
    return (f'<g fill-rule="evenodd"><path fill="{ink}" d="{LOGO["stack"]}"/>'
            f'<path fill="{ORANGE}" d="{LOGO["forge"]}"/><g fill="{ink}">{LOGO["os"]}</g></g>')


def png(path, svg, width):
    path.parent.mkdir(parents=True, exist_ok=True)
    cairosvg.svg2png(bytestring=svg.encode(), write_to=str(path), output_width=width)


def svg(x, y, w, h, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w}" height="{h}">'
            f"<defs>{defs}</defs>{body}</svg>")


def wallpaper(path, width, height):
    """Mountain at dusk with the Stack Forge OS name in the sky."""
    H = 1920 * height / width
    b = H - 1080  # keep the mountains on the bottom edge for taller screens
    defs = """
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#070D19"/>
      <stop offset=".42" stop-color="#14284A"/><stop offset=".62" stop-color="#3C4468"/>
      <stop offset=".76" stop-color="#C4532A"/><stop offset=".86" stop-color="#FB7A2E"/></linearGradient>
    <radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#FF9A4D" stop-opacity=".55"/>
      <stop offset="1" stop-color="#FB5A0B" stop-opacity="0"/></radialGradient>
    <linearGradient id="lit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#34466E"/><stop offset="1" stop-color="#16213A"/></linearGradient>
    <linearGradient id="dark" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1B2745"/><stop offset="1" stop-color="#0D1629"/></linearGradient>"""
    scale = 820 / (RIGHT - LEFT)
    logo_y = H * 0.15
    embers = "".join(f'<circle cx="{x}" cy="{y + b}" r="{r}" fill="#FF9A4D" opacity="{o}"/>' for x, y, r, o in (
        (420, 700, 2.2, .7), (515, 610, 1.6, .5), (640, 660, 1.8, .6), (1290, 640, 2, .6), (1385, 560, 1.5, .45),
        (1500, 690, 2.4, .7), (1610, 600, 1.6, .5), (300, 590, 1.4, .4), (1720, 660, 1.8, .5), (210, 690, 2, .55)))
    body = f"""
    <rect width="1920" height="{H}" fill="url(#sky)"/>
    <ellipse cx="960" cy="{860 + b}" rx="1050" ry="330" fill="url(#glow)"/>
    <g transform="translate(0 {b})">
      <path d="M0 850L190 742L330 800L500 706L700 840L900 760L1100 830L1330 716L1500 790L1700 700L1920 800V1080H0Z" fill="#5A3A4C"/>
      <path d="M360 1080L640 850L760 716L850 640L960 520L1035 612L1110 660L1250 812L1420 930L1640 1080Z" fill="url(#lit)"/>
      <path d="M960 520L1035 612L1110 660L1250 812L1420 930L1640 1080H1150L1070 930L1000 800L985 650Z" fill="url(#dark)"/>
      <path d="M960 520L985 650L950 700L905 640L850 640Z" fill="#FF9A4D" opacity=".22"/>
      <path d="M0 960L240 890L470 965L720 915L980 1000L1280 935L1560 1005L1920 920V1080H0Z" fill="#0A1120"/>
    </g>{embers}
    <g transform="translate({960 - 410} {logo_y}) scale({scale}) translate({-LEFT} {-TOP})">{icon()}{words()}</g>"""
    raw = cairosvg.svg2png(bytestring=svg(0, 0, 1920, H, body, defs).encode(), output_width=width, output_height=height)
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    # A little noise hides visible bands in the dark sky.
    noise = np.random.default_rng(7).integers(-1, 2, img.shape[:2] + (1,), dtype=np.int16)
    img = cv2.add(img.astype(np.int16), np.repeat(noise, 3, axis=2)).clip(0, 255).astype(np.uint8)
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 93])


def main():
    walls = OUT / "wallpapers" / "StackForge" / "contents"
    for w, h in ((1920, 1080), (1920, 1200), (3840, 2160)):
        wallpaper(walls / "images" / f"{w}x{h}.jpg", w, h)
    preview = cv2.resize(cv2.imread(str(walls / "images" / "1920x1080.jpg")), (500, 281), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(walls / "screenshot.jpg"), preview)

    # Startup animation parts, drawn for a 1920x1080 screen.
    boot = OUT / "plymouth" / "themes" / "stackforge"
    k = 760 / (RIGHT - LEFT)
    for i, bar in enumerate(LOGO["bars"]):
        body = f'<path fill="{ORANGE}" d="{bar["edge"]}"/><path fill="{WHITE}" d="{bar["front"]}"/>'
        png(boot / f"bar{i + 1}.png", svg(LEFT, bar["y"] - 2, 430, 68, body), round(430 * k))
    png(boot / "anvil.png", svg(LEFT, 590, 430, 168, anvil()), round(430 * k))
    png(boot / "words.png", svg(730, 360, RIGHT - 720, 400, words()), round((RIGHT - 720) * k))
    glow = '<radialGradient id="g"><stop offset="0" stop-color="#FFD9B0" stop-opacity=".95"/><stop offset=".25" stop-color="#FF8A3C" stop-opacity=".6"/><stop offset="1" stop-color="#FB5A0B" stop-opacity="0"/></radialGradient>'
    png(boot / "spark.png", svg(0, 0, 360, 90, '<ellipse cx="180" cy="45" rx="180" ry="45" fill="url(#g)"/>', glow), 360)
    png(boot / "track.png", svg(0, 0, 320, 6, '<rect width="320" height="6" rx="3" fill="#2A3C5C"/>'), 320)
    png(boot / "glint.png", svg(0, 0, 90, 6, f'<rect width="90" height="6" rx="3" fill="{ORANGE}"/>'), 90)

    # App menu and system icon. "symbolic" sizes are covered by the SVG.
    icons = OUT / "icons" / "hicolor"
    mark = svg(218, 298, 480, 480, icon())
    (icons / "scalable" / "apps").mkdir(parents=True, exist_ok=True)
    (icons / "scalable" / "apps" / "stackforge-os.svg").write_text(mark)
    for size in (48, 256):
        png(icons / f"{size}x{size}" / "apps" / "stackforge-os.png", mark, size)


if __name__ == "__main__":
    main()
