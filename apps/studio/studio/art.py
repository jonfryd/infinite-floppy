"""Rasterize the studio's scene plates and compose the reusable disk furniture."""

import base64
from pathlib import Path
import unicodedata

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from .freedom import two_voices
from .models import ROOT
from .perspective import silhouette
from .visuals import is_portrait, prompts_for, visible_form
from .stories import FINALS, ROOMS

BRAND = ROOT / "games" / "neptune" / "assets"
BAYER = np.asarray(
    [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32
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


# Each octal digit is one 3-pixel scan line. A tiny hand-cut bitmap keeps
# letter strokes intact at 1x, including on machines without system fonts.
LETTERS = dict(
    zip(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-'.:!&?",
        (
            "25755 65656 34443 65556 74647 74644 34553 55755 72227 11152 "
            "55655 44447 57755 57775 25552 65644 25573 65655 74217 72222 "
            "55557 55552 55775 55255 55222 71247 75557 26227 71247 71317 "
            "55711 74617 34652 71122 75757 75713 00700 22000 00002 02020 "
            "22202 25253 71202"
        ).split(),
        strict=True,
    )
)


def label_lines(title):
    cleaned = (
        unicodedata.normalize("NFKD", title).upper().encode("ascii", "ignore").decode()
    )

    def width(words):
        # Four pixels per glyph. A two-pixel space keeps long words intact.
        return 4 * len(words) - 2 * words.count(" ")

    if width(cleaned) <= 58:
        return [cleaned]
    splits = [
        (cleaned[:i], cleaned[i + 1 :]) for i, c in enumerate(cleaned) if c == " "
    ]
    fits = [pair for pair in splits if max(map(width, pair)) <= 58]
    if fits:
        return min(fits, key=lambda pair: abs(width(pair[0]) - width(pair[1])))
    return [cleaned[:13].rstrip() + "-", cleaned[13:].lstrip()]


def typeset(sticker, title):
    rows = label_lines(title)
    for row, text in enumerate(rows):
        y = (9 - len(rows) * 3) + 7 * row
        x = 3
        for letter in text:
            if letter == " ":
                x += 2
                continue
            bits = LETTERS.get(letter, LETTERS["?"])
            for dy, mask in enumerate(bits):
                for dx in range(3):
                    if int(mask) & (4 >> dx):
                        sticker.putpixel((x + dx, y + dy), 0)
            x += 4


def label(cover, title):
    sticker = Image.new("P", (75, 42), 28)
    sticker.putpalette(palette())
    sticker.paste(raster(cover, (71, 23)), (2, 17))
    typeset(sticker, title)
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


def illustrate(draft, target: Path, artist, seed, report, *, takes=4):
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

    wild = draft["plan"].get("perspective", {}).get("scenery") == "wild"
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
        descriptions = prompts_for(name, description, draft)
        solo = is_portrait(draft["plan"], name)
        # With one speaking role, spend the second pair of extra takes
        # on the harder illustration of both protagonists together.
        extra = solo or (name == "shared" and two_voices(draft["plan"]))
        candidates = [
            artist.render(
                descriptions[n % len(descriptions)],
                (seed + 97 * i + n * 104729) % 2**32,
            )
            for n in range(takes + (2 if extra else 0))
        ]
        focus = (
            ""
            if silhouette(draft["plan"])
            else {
                "meeting": "A close up portrait of one face, sharp detailed eyes. ",
                "square": "A person in the foreground. " if solo else "",
                "shared": "Two people together. ",
            }.get(name, "")
        )
        if silhouette(draft["plan"]):
            profile = draft["plan"]["perspective"]
            focus = draft["plan"].get("medium", profile["habitat"]) + ". "
            if name in ("cover", "arrival", "shared", *FINALS):
                focus += draft["plan"].get("anatomy", profile["form"]) + ". "
        image = artist.selector.choose(
            visible_form(draft["plan"], focus + description),
            candidates,
            solo=solo,
            wild=wild,
        )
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
            if name == "arrival":
                # Show just the opening frame while the rest of the disk
                # is being drawn. Never serve a directory of draft files.
                png = (target / "arrival.png").read_bytes()
                report(preview={"image": base64.b64encode(png).decode("ascii")})
            if name in ("gate", "stage"):
                variant, line = (
                    ("open_gate", draft["one"]["after"])
                    if name == "gate"
                    else ("performed", draft["three"]["after"])
                )
                save(variant, raster(image, lit=True), line, True)
    return records
