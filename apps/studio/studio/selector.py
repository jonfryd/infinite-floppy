"""Rank new local renders for subject, composition and readability at disk size."""

import numpy as np
from PIL import Image

from .models import MODELS

# Compare the subject with common failures of a panoramic illustration.
AVOID = [
    "a team of identical people, copied character sprites, a contact sheet",
    "a split screen with two separate pictures, a comic strip with multiple panels",
    "a game sprite sheet with icons on a plain white background",
    "a blank background, flat solid colour",
    "a poster with writing, logo, words, text labels",
    "multiple copies of an object floating in empty space",
]


def quality(raw):
    """Reward an edge-to-edge scene with detail in several regions and readable contrast."""
    thumb = np.array(raw.convert("L").resize((96, 36)), dtype=float)
    patches = thumb.reshape(3, 12, 4, 24).std(axis=(1, 3))
    midtones = np.mean((thumb > 18) & (thumb < 238))
    gradient = np.abs(np.diff(thumb, axis=1))
    # A character sheet typically repeats one tile across the canvas.
    repetition = min(
        np.mean(np.abs(thumb[:, :-n] - thumb[:, n:])) for n in range(24, 56)
    )
    return float(
        np.mean(np.minimum(patches, 55))
        + 70 * midtones
        + np.mean(np.minimum(gradient, 32))
        - max(0, 25 - repetition)
        - 36 * np.mean(patches < 9)
    )


def divider(raw):
    """Look for a strong vertical edge that persists across almost every row.

    A portrait next to a second close-up can fool semantic scoring. The seam
    between them often gives it away. Ordinary edges usually break at the
    horizon or fall away in the shadows. Use only a soft penalty.
    """
    pic = np.asarray(raw.convert("RGB").resize((640, 96)), dtype=np.int16)
    edges = np.max(np.abs(np.diff(pic[:, 128:-128], axis=1)), axis=2)
    strength = float(np.percentile(edges, 10, axis=0).max())
    return min(8.0, max(0.0, (strength - 52) / 14))


class Selector:
    def __init__(self):
        import torch
        from transformers import CLIPModel, CLIPTokenizerFast, CLIPImageProcessor

        local = MODELS / "selector"
        self.torch = torch
        self.model = (
            CLIPModel.from_pretrained(
                local,
                local_files_only=True,
                use_safetensors=True,
                dtype=torch.float16,
            )
            .to("cuda")
            .eval()
        )
        self.tokenizer = CLIPTokenizerFast.from_pretrained(local, local_files_only=True)
        self.processor = CLIPImageProcessor.from_pretrained(
            local, local_files_only=True
        )

    def scores(self, description, images, *, solo=False, wild=False):
        # A center crop alone can miss the main subject on a wide disk.
        whole = [im.resize((224, 224), Image.Resampling.BICUBIC) for im in images]
        with self.torch.inference_mode():
            unwanted = list(AVOID)
            if wild:
                unwanted.extend(
                    (
                        "a person standing in the landscape, a human silhouette, a human face",
                        "a building, a room with furniture, man-made machines",
                        "product photography, arranged objects, ornaments or containers on a table",
                    )
                )
            if solo:
                unwanted.append(
                    "the same person drawn twice, two heads, twins, duplicate faces"
                )
            inputs = self.tokenizer(
                [description, *unwanted],
                padding=True,
                truncation=True,
                max_length=77,
                return_tensors="pt",
            ).to("cuda")
            pixels = self.processor(
                images=whole + images, return_tensors="pt"
            ).pixel_values
            result = self.model(
                **inputs, pixel_values=pixels.to("cuda", self.torch.float16)
            )
            full, center = (
                result.logits_per_image.float()
                .cpu()
                .numpy()
                .reshape(2, len(images), -1)
            )
        matching = 0.65 * full + 0.35 * center
        visual = np.array([quality(image) for image in images])
        seams = np.array([divider(image) for image in images])
        return (
            matching[:, 0] - 0.6 * matching[:, 1:].max(axis=1) + 0.085 * visual - seams
        )

    def choose(self, description, images, *, solo=False, wild=False):
        return images[
            int(self.scores(description, images, solo=solo, wild=wild).argmax())
        ]
