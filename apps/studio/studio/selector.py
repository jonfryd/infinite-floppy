"""Rank new local renders for subject, composition and readability at disk size."""

import numpy as np
from PIL import Image

from .models import MODELS

# Compare the subject with common failures of a panoramic illustration.
AVOID = [
    "a team of identical people, copied character sprites, a contact sheet",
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

    def scores(self, description, images):
        # A center crop alone can miss the main subject on a wide disk.
        whole = [im.resize((224, 224), Image.Resampling.BICUBIC) for im in images]
        with self.torch.inference_mode():
            inputs = self.tokenizer(
                [description, *AVOID],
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
        return matching[:, 0] - 0.6 * matching[:, 1:].max(axis=1) + 0.085 * visual

    def choose(self, description, images):
        return images[int(self.scores(description, images).argmax())]
