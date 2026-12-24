"""Regenerate the tray icons. Run from this directory: `python3 generate.py`. Needs Pillow.

# What the icon is

The Phew Blue mark with three gold lines of text over its corner, right-aligned: the panel
the app draws on the desktop.

icon.svg is the master (phew.blue shows it on a dark tile); icon-small.svg is
the same idea with thicker lines and bigger gaps, for 32 px and under.

# Why the artwork is drawn at every size

Windows asks the tray for 16px (SM_CXSMICON at 100% scaling). Shrinking a 256px outline
that far leaves a pale smudge, so each size is rendered from the vector on its own.

# Why there are two sets

The tray takes one icon and cannot follow the Windows theme by itself, so the app picks
a set at startup from SystemUsesLightTheme. The mark is brand blue in both; the gold is
deeper on a light taskbar, where the pale one washes out.
"""
import re
from PIL import Image, ImageDraw

BLUE = (0, 146, 202, 255)       # brand phew-blue
GOLD = (255, 209, 102, 255)     # brand gold, on dark
GOLD_LIGHT = (255, 183, 3, 255) # brand deep gold, on light
ICO_SIZES = (16, 20, 24, 32, 48, 256)
SMALL = 32                      # up to here the bolder drawing is used
APP_ICON_SIZE = 512
SS = 8                          # supersample factor


def flatten(d, steps=24):
    """Flatten an SVG path to polygons. Handles M/L/H/V/C/A/Z, absolute and relative."""
    import math
    toks = re.findall(r'[MmLlHhVvCcAaZz]|-?\d*\.?\d+(?:e-?\d+)?', d)
    subs, cur, i, cmd = [], [], 0, None
    x = y = sx = sy = 0.0

    def num():
        nonlocal i
        i += 1
        return float(toks[i - 1])

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]; i += 1
        up, ox, oy = cmd.upper(), (x if cmd.islower() else 0), (y if cmd.islower() else 0)
        if up == 'Z':
            if cur: subs.append(cur)
            cur, x, y = [], sx, sy
        elif up == 'M':
            if cur: subs.append(cur)
            x, y = ox + num(), oy + num(); sx, sy = x, y; cur = [(x, y)]
            cmd = 'l' if cmd == 'm' else 'L'
        elif up == 'L':
            x, y = ox + num(), oy + num(); cur.append((x, y))
        elif up == 'H':
            x = ox + num(); cur.append((x, y))
        elif up == 'V':
            y = oy + num(); cur.append((x, y))
        elif up == 'C':
            p = [num() for _ in range(6)]
            p = [v + (ox, oy)[k % 2] for k, v in enumerate(p)]
            for k in range(1, steps + 1):
                t = k / steps; u = 1 - t
                cur.append((u**3*x + 3*u*u*t*p[0] + 3*u*t*t*p[2] + t**3*p[4], u**3*y + 3*u*u*t*p[1] + 3*u*t*t*p[3] + t**3*p[5]))
            x, y = p[4], p[5]
        else:
            raise ValueError(f'path command {cmd}')
    if cur: subs.append(cur)
    return subs


def parts(path):
    """[(is_gold, polygons)] for each path in one of the two drawings."""
    src = open(path, encoding='utf-8').read()
    return [(fill.lower() == '#ffd166', flatten(d)) for fill, d in re.findall(r'<path fill="(#\w+)"[^>]* d="([^"]+)"', src)]


DRAWINGS = {'small': parts('icon-small.svg'), 'full': parts('icon.svg')}


def icon(size, gold):
    """The mark, as large as the size allows, with its gold parts in `gold`."""
    drawing = DRAWINGS['small' if size <= SMALL else 'full']
    pts = [p for _, subs in drawing for s in subs for p in s]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    n = size * SS
    s = n * 0.98 / max(x1 - x0, y1 - y0)
    ox, oy = (n - (x1 - x0) * s) / 2 - x0 * s, (n - (y1 - y0) * s) / 2 - y0 * s
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for is_gold, subs in drawing:
        for sub in subs:
            dr.polygon([(ox + px * s, oy + py * s) for px, py in sub], fill=gold if is_gold else BLUE)
    return im.resize((size, size), Image.LANCZOS)


def save_ico(path, gold):
    frames = [icon(s, gold) for s in ICO_SIZES]
    frames[-1].save(path, format='ICO', sizes=[(s, s) for s in ICO_SIZES], append_images=frames[:-1])
    print('wrote', path)


save_ico('wallpaper-info.ico', GOLD)
save_ico('wallpaper-info-light.ico', GOLD_LIGHT)
icon(APP_ICON_SIZE, GOLD).save('app-icon.png')
print('wrote app-icon.png')
