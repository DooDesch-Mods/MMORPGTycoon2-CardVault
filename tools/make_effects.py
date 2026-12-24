"""Draw the effect strips in assets/fx. Needs Pillow. The output is deterministic and committed.

The framework loads at most 128 different images per game session for all mods together, so the strips
stay short: spinner 8, glow 9, shine 8, burst 12.
"""
from pathlib import Path
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / 'assets/fx'
TYPES = {'class': (92, 190, 255), 'monster': (255, 112, 84), 'boss': (255, 204, 84)}


def save(image, name):
    image.save(OUT / f'{name}.png', optimize=True)


def tinted(mask, color):
    image = Image.new('RGBA', mask.size, color + (0,))
    image.putalpha(mask)
    return image


def spinner():
    size, big = 64, 256
    for frame in range(8):
        mask = Image.new('L', (big, big), 0)
        draw = ImageDraw.Draw(mask)
        for dot in range(8):
            angle = math.tau * dot / 8 - math.pi / 2
            x, y = big / 2 + math.cos(angle) * 90, big / 2 + math.sin(angle) * 90
            age = (frame - dot) % 8
            radius = 24 - age * 1.8
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=int(255 * (1 - age / 8) ** 1.4))
        save(tinted(mask.resize((size, size), Image.LANCZOS), (150, 215, 255)), f'spin{frame}')


def glow():
    # Shown behind the artwork and 8 pixels larger on each side.
    width, height, pad = 236, 408, 8
    for name, color in TYPES.items():
        for step, strength in enumerate((0.55, 0.78, 1.0)):
            mask = Image.new('L', (width, height), 0)
            ImageDraw.Draw(mask).rounded_rectangle((pad - 3, pad - 3, width - pad + 2, height - pad + 2), 6, fill=255)
            soft = mask.filter(ImageFilter.GaussianBlur(4))
            soft = ImageChops.lighter(soft, mask.filter(ImageFilter.GaussianBlur(1)))
            # Hollow, so a card with transparent corners does not show a coloured block.
            ImageDraw.Draw(soft).rectangle((pad + 4, pad + 4, width - pad - 5, height - pad - 5), fill=0)
            save(tinted(soft.point(lambda v: int(v * strength)), color), f'glow_{name}{step}')


def shine():
    # A light band crosses the card; the first frames also carry a short, soft flash.
    width, height = 110, 196
    for frame in range(8):
        part = frame / 7
        centre = -60 + part * (width + height * 0.5 + 60)
        flash = max(0.0, 0.5 - frame * 0.17)
        mask = Image.new('L', (width, height))
        mask.putdata([int(255 * min(0.85, flash + 0.75 * math.exp(-((x + y * 0.5 - centre) / 13) ** 2)))
                      for y in range(height) for x in range(width)])
        save(tinted(mask, (240, 250, 255)), f'shine{frame}')


def burst():
    width, height, scale, frames = 266, 225, 2, 12
    dice = random.Random(26719430)
    colors = [(255, 214, 96), (255, 244, 200), (110, 205, 255), (255, 150, 90)]
    sparks = [(dice.uniform(0, math.tau), dice.uniform(35, 125), dice.uniform(6.0, 12.0), dice.choice(colors))
              for _ in range(54)]
    for frame in range(frames):
        part = (frame + 1) / frames
        ease, fade = 1 - (1 - part) ** 3, 1 - part ** 2
        image = Image.new('RGBA', (width * scale, height * scale), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        cx, cy = width * scale / 2, height * scale / 2
        ring = 104 * ease * scale
        draw.ellipse((cx - ring, cy - ring, cx + ring, cy + ring), outline=(255, 226, 140, int(200 * fade * fade)),
                     width=max(1, int(8 * (1 - part) * scale)))
        for angle, reach, size, color in sparks:
            distance = reach * ease * scale
            x = cx + math.cos(angle) * distance
            y = cy + math.sin(angle) * distance * 0.8 + 26 * part * part * scale
            tail = 22 * (1 - part) * scale
            alpha = int(255 * fade)
            draw.line((x - math.cos(angle) * tail, y - math.sin(angle) * tail, x, y), fill=color + (alpha // 2,), width=5)
            radius = size * (1 - part * 0.6) * scale / 2
            draw.polygon(((x, y - radius * 1.6), (x + radius, y), (x, y + radius * 1.6), (x - radius, y)), fill=color + (alpha,))
        save(image.resize((width, height), Image.LANCZOS), f'burst{frame:02d}')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for strip in (spinner, glow, shine, burst):
        strip()
    files = sorted(OUT.glob('*.png'))
    print(f'{len(files)} images, {sum(f.stat().st_size for f in files)} bytes in {OUT}')
