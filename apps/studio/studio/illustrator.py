"""Local, revision-pinned diffusion. No downloads or image calls at play time."""

from .selector import Selector
from .models import BRUSH, MODELS, PEN


class Illustrator:
    def __init__(self):
        # Keep the CLI, API tests and disk reader independent of the CUDA stack.
        import torch
        from accelerate import init_empty_weights
        from diffusers import (
            EulerDiscreteScheduler,
            StableDiffusionXLPipeline,
            UNet2DConditionModel,
        )
        from safetensors.torch import load_file

        if not torch.cuda.is_available():
            raise RuntimeError("The illustrator needs a CUDA GPU.")
        base = MODELS / "sdxl"
        with init_empty_weights():
            net = UNet2DConditionModel.from_config(
                UNet2DConditionModel.load_config(base / "unet")
            )
        net.load_state_dict(load_file(str(MODELS / BRUSH)), assign=True)
        self.pipe = StableDiffusionXLPipeline.from_pretrained(
            str(base),
            unet=net,
            torch_dtype=torch.float16,
            variant="fp16",
            use_safetensors=True,
            local_files_only=True,
            add_watermarker=False,
        )
        self.pipe.scheduler = EulerDiscreteScheduler.from_config(
            self.pipe.scheduler.config, timestep_spacing="trailing"
        )
        self.pipe.load_lora_weights(str(MODELS), weight_name=PEN, local_files_only=True)
        self.pipe.fuse_lora(lora_scale=0.36)
        self.pipe.unload_lora_weights()
        self.pipe.set_progress_bar_config(disable=True)
        self.pipe.to("cuda")
        self.torch = torch
        self.pipe.vae.to(torch.bfloat16)
        self.selector = Selector()

    def render(self, scene: str, seed: int):
        torch = self.torch
        with torch.inference_mode():
            latents = self.pipe(
                prompt=scene,
                width=1344,
                height=512,
                output_type="latent",
                num_inference_steps=8,
                guidance_scale=0.0,
                generator=torch.Generator(device="cuda").manual_seed(seed),
            ).images
            latent = latents.to(torch.bfloat16) / self.pipe.vae.config.scaling_factor
            pixels = self.pipe.vae.decode(latent, return_dict=False)[0]
            return self.pipe.image_processor.postprocess(pixels, output_type="pil")[0]
