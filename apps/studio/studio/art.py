"""Rasterize the studio's scene plates and compose the reusable disk furniture."""

from pathlib import Path
import textwrap

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

from .models import ROOT
from .stories import FINALS, ROOMS

BRAND = ROOT / "games" / "neptune" / "assets"
BAYER = np.asarray(
    [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32
)


def quality(raw):
    """Reward an edge-to-edge scene with detail in several regions and readable contrast."""
    thumb = np.array(raw.convert("L").resize((96, 36)), dtype=float)
    patches = thumb.reshape(3, 12, 4, 24).std(axis=(1, 3))
    midtones = np.mean((thumb > 18) & (thumb < 238))
    gradient = np.abs(np.diff(thumb, axis=1))
    return float(
        np.mean(np.minimum(patches, 55))
        + 70 * midtones
        + np.mean(np.minimum(gradient, 32))
    )


def palette():
    with Image.open(BRAND / "title.png") as screen:
        return screen.getpalette()


def raster(raw, size=(320, 120), *, lit=False):
    """Keep shadows blue, add a 4x4 ordered dither, then index to the shared 32 inks."""
    pic = ImageOps.fit(raw.convert("RGB"), size, method=Image.Resampling.LANCZOS)
    pic = pic.filter(ImageFilter.UnsharpMask(radius=1, percent=106, threshold=5))
    pal = palette()
    rgb = np.asarray(pic, dtype=np.float32)
    light = rgb.mean(axis=2)
    lo, hi = np.percentile(light, [2, 99])
    span = max(120, hi - lo)
    rgb = (rgb - lo) * (223 / span) + 10
    dark = np.clip(1 - (rgb.mean(axis=2) / 160), 0, 1)
    rgb[:, :, 2] += dark * 32
    rgb[:, :, 0] *= 1 - dark * 0.1
    if lit:
        rgb = rgb * [1.16, 1.10, 1.02] + [16, 13, 4]
    w, h = size
    dither = np.tile(BAYER, ((h + 3) // 4, (w + 3) // 4))[:h, :w] - 7.5
    rgb = np.clip(rgb + dither[:, :, None] * 2.35, 0, 255)
    colors = np.array(pal, dtype=np.float32).reshape(-1, 3)
    distance = ((rgb[:, :, None, :] - colors) ** 2) @ np.array(
        [0.85, 1.2, 0.9], dtype=np.float32
    )
    result = Image.fromarray(distance.argmin(axis=2).astype("uint8"))
    result.putpalette(pal)
    return result


def lights(image, seed):
    """Place small timed glints on separate existing light sources, away from the border."""
    grid = np.asarray(image)
    points = []
    rng = np.random.default_rng(seed)
    y, x = np.where(np.isin(grid, [8, 9, 17, 26, 27, 28]))
    for i in rng.permutation(len(y)):
        u, v = int(x[i]), int(y[i])
        if not (8 < u < grid.shape[1] - 8 and 6 < v < grid.shape[0] - 6):
            continue
        if any(abs(u - p["x"]) < 80 for p in points):
            continue
        if np.mean(grid[v - 4 : v + 5, u - 4 : u + 5] == grid[v, u]) > 0.42:
            continue
        points.append(
            dict(
                kind="glint",
                x=u,
                y=v,
                width=1,
                color="#fff2cb",
                period=int(rng.integers(3400, 7800)),
            )
        )
        if len(points) == 2:
            break
    return points


def label(cover, title):
    # A tiny print for the physical disk. The large legible title stays live HTML.
    sticker = Image.new("P", (75, 42), 28)
    sticker.putpalette(palette())
    sticker.paste(raster(cover, (71, 23)), (2, 17))
    font = ImageFont.load_default(size=9)
    lines = textwrap.wrap(title, width=17)[:2]
    text = Image.new("L", (140, 19))
    ink = ImageDraw.Draw(text)
    for i, line in enumerate(lines):
        ink.text((0, 9 * i), line, 255, font=font, anchor="lt")
    text = text.crop(text.getbbox())
    text.thumbnail((55, 13))
    sticker.paste(
        0,
        (3, (17 - text.height) // 2, 3 + text.width, (17 + text.height) // 2),
        text.point(lambda x: 255 if x > 94 else 0),
    )
    ink = ImageDraw.Draw(sticker)
    for x, color in ((63, 29), (66, 1), (69, 25)):
        ink.polygon([(x, 4), (x + 2, 4), (x - 1, 10), (x - 3, 10)], fill=color)
    return sticker


def furniture(cover, title):
    sticker = label(cover, title)
    for name in ("title", "inserted", "box", "drive"):
        with Image.open(BRAND / (name + ".png")) as source:
            plate = source.copy()
        if name == "box":
            plate.paste(raster(cover, (145, 76)), (153, 33))
            plate.paste(sticker, (48, 101))
        if name == "drive":
            # Use the same trapezoid as the player animation's projected disk.
            for row in range(36):
                y = round(row * 41 / 35)
                x = round(89 - 11 * row / 35)
                strip = sticker.crop((0, y, 75, y + 1)).resize(
                    (300 - 2 * x, 1), Image.Resampling.NEAREST
                )
                plate.paste(strip, (x, 108 + row))
        yield name, plate


def illustrate(draft, target: Path, artist, seed, report, *, takes=2):
    target.mkdir(parents=True, exist_ok=True)
    records = {}
    seen = set()

    def save(name, plate, alt, animated=False):
        if len(plate.getcolors()) < 8 or plate.tobytes() in seen:
            raise ValueError(f"{name} did not render a distinct scene.")
        seen.add(plate.tobytes())
        plate.save(target / (name + ".png"))
        records[name] = dict(file=f"assets/{name}.png", alt=alt)
        if animated:
            records[name]["layers"] = lights(plate, seed + len(records))

    prompts = {"cover": draft["plan"]["cover"], "shared": draft["plan"]["shared"]}
    prompts.update({key: draft["rooms"][key]["visual"] for key in ROOMS})
    prompts.update({key: draft["endings"][key]["visual"] for key in FINALS})
    for i, (name, description) in enumerate(prompts.items()):
        report(
            stage="Illustrating the disk",
            image=i + 1,
            images=len(prompts),
            progress=68 + int(21 * i / len(prompts)),
        )
        prompt = (
            f"{description}, {draft['plan']['palette']}, detailed cinematic pixel art, "
            "1990s adventure game backdrop, vibrant amber glow, deep indigo shadows, "
            "dramatic rim light, atmospheric matte painting"
        )
        candidates = [
            artist.render(prompt, (seed + 97 * i + n * 104729) % 2**32)
            for n in range(takes)
        ]
        image = max(candidates, key=quality)
        if name == "cover":
            for key, screen in furniture(image, draft["plan"]["title"]):
                description_by_scene = {
                    "title": "Infinite Floppy. A bright blue disk flies over a starlit purple mountain range.",
                    "box": draft["plan"]["title"] + ". " + description,
                    "drive": "The new disk slides into the drive.",
                    "inserted": "The disk is latched. The drive light glows.",
                }
                save(key, screen, description_by_scene[key], key == "title")
        else:
            save(name, raster(image), description, True)
            if name in ("gate", "stage"):
                variant, line = (
                    ("open_gate", draft["one"]["after"])
                    if name == "gate"
                    else ("performed", draft["three"]["after"])
                )
                save(variant, raster(image, lit=True), line, True)
    return records
