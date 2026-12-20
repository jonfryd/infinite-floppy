# Infinite Floppy · Third-party notices

## Player and website

The player uses [Jersey 15](https://github.com/scfried/soft-type-jersey) and [Press Start 2P](https://github.com/google/fonts/tree/main/ofl/pressstart2p) under the SIL Open Font License 1.1. Press Start 2P has a reserved font name. The Disk Box website uses Jersey 15 and includes its license in `font-license.txt`.

The player also bundles Ajv, fast-deep-equal, json-schema-traverse and jsonc-parser under MIT, and fast-uri under BSD-3-Clause. The build collects dependency versions, copyright notices and license texts in `dist/licenses.md` and embeds them in each standalone HTML game. Preserve those notices when redistributing the player. The [npm lockfile](https://github.com/jonfryd/infinite-floppy/blob/main/package-lock.json) lists build and test dependencies as well.

## Local Studio

The optional generator downloads native software and weights separately. The public demo and exported games contain no model weights. Follow each upstream license when using or redistributing those components. Check use restrictions, including any that apply to outputs, before sharing generated material.

| Component | Upstream terms |
| --- | --- |
| [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/b13514) | [MIT](https://github.com/ggml-org/llama.cpp/blob/b13514/LICENSE) |
| [Qwen3.6-27B GGUF](https://huggingface.co/unsloth/Qwen3.6-27B-GGUF) | Apache-2.0 |
| [Stable Diffusion XL base 1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0) | [OpenRAIL++](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/blob/main/LICENSE.md) |
| [SDXL Lightning](https://huggingface.co/ByteDance/SDXL-Lightning) | OpenRAIL++ |
| [Pixel Art XL](https://huggingface.co/nerijs/pixel-art-xl) | CreativeML Open RAIL-M |
| [LAION CLIP ViT-B/32](https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K) | MIT |

See the [model installer](https://github.com/jonfryd/infinite-floppy/blob/main/apps/studio/studio/models.py) for exact revisions and the [Python requirements](https://github.com/jonfryd/infinite-floppy/blob/main/apps/studio/requirements.txt) for local runtime dependencies. These components retain their upstream terms.
