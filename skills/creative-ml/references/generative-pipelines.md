# Image / video generation models inside a pipeline - and data ethics

Everything here is **untested in this repo** (no GPU, no model weights, no API keys, no network services).

## Where generative models fit
Procedural source (CPPN, NCA, p5 sketch, TouchDesigner) -> **img2img / ControlNet / video model** (style, detail)
-> compositing / projection mapping / export. Keep the procedural stage: it gives you control, repeatability and
your own visual signature; the model adds texture.

## Local: diffusers (Python)
- `DiffusionPipeline.from_pretrained(id, use_safetensors=True).to("cuda")`, `pipe(prompt).images[0]` (PIL).
  ~1.4 B parameters for SD 1.5: a GPU is strongly recommended; Apple Silicon via `mps`.
- img2img: `AutoPipelineForImage2Image.from_pretrained(id, torch_dtype=torch.float16, use_safetensors=True)`;
  `pipe(prompt, image=init, strength=0.5)`. `strength` 1.0 ignores the input; it also scales the steps
  (50 steps x 0.8 = 40 denoising steps). ControlNet (depth / canny) keeps structure from your render.
- `examples/diffusers_img2img_loop.py` restyles a frame folder with a fixed seed (`torch.Generator` seeding is
  general diffusers practice; the quicktour itself seeds `torch.manual_seed`). Still expect flicker between frames:
  lower strength, ControlNet, or a video model help.
- Read each model's licence before use (the quicktour says so for Stable Diffusion); some checkpoints are gated.

## Local: ComfyUI (node graph, HTTP API)
- Export the graph in API format; `POST /prompt` with `{"prompt": graph, "client_id": id}` on 127.0.0.1:8188;
  watch `ws /ws?clientId=...` or poll `GET /history/{prompt_id}`; fetch images via `GET /view?filename&subfolder&type`.
  `examples/comfyui_submit.py` patches node inputs from the command line (`--set 6.text="..." --set 3.seed=42`)
  so a sketch or a sensor can drive generation.

## Hosted APIs (Runway and others)
- Runway's SDKs read the key from the `RUNWAYML_API_SECRET` environment variable; its docs say not to hard-code
  keys and to use a secret manager in production. Rules for this repo: **never put keys in code, examples,
  HTML or git**; browsers must call your own small server, never the provider with a key; log request ids,
  not keys. `scripts/verify.sh` greps the examples for hard-coded keys.

## Dataset ethics and licensing (checklist)
- Train on material you made, commissioned, or that is licensed for ML training; keep the licence text with
  the data. "Publicly visible" is not a licence. Respect opt-outs and artists' wishes.
- People: get consent for faces/voices/bodies; never train recognisers on visitors; process camera data
  on-device (see computer-vision-input privacy notes).
- Document the dataset (Datasheets for Datasets: motivation, composition, collection process, recommended uses)
  and the model (which base model + licence, prompts, seeds) - `diffusers_img2img_loop.py` writes a
  `PROVENANCE.txt` next to the frames.
- Check the output licence of a hosted service before commercial / exhibition use, and credit models and data.
- Bias: small hand-collected datasets encode who collected them; test the piece with people unlike you.
