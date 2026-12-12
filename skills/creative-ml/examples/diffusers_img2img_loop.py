"""Use a local diffusion model as ONE stage of a generative pipeline (code-only: not run here - no GPU,
no model weights downloaded). Takes procedural frames (e.g. cppn.py output) and restyles each with
img2img at low strength, re-using the same seed so the sequence stays coherent.
Setup (on your own machine): pip install diffusers transformers accelerate torch  (+ accept the model licence
on the Hub). Model id is a placeholder - pick one whose licence allows your use.
Usage: python3 diffusers_img2img_loop.py frames_in/ frames_out/ --prompt "ink on rice paper" --strength 0.35"""
import argparse, glob, os


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--model", default=os.environ.get("DIFFUSION_MODEL", "stabilityai/stable-diffusion-xl-base-1.0"))
    ap.add_argument("--strength", type=float, default=0.35)   # 0 = keep input, 1 = ignore input
    ap.add_argument("--steps", type=int, default=30); ap.add_argument("--seed", type=int, default=1234)
    a = ap.parse_args()
    import torch                                              # heavy imports only when actually running
    from diffusers import AutoPipelineForImage2Image
    from PIL import Image
    dev = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    pipe = AutoPipelineForImage2Image.from_pretrained(
        a.model, torch_dtype=torch.float16 if dev == "cuda" else torch.float32, use_safetensors=True).to(dev)
    os.makedirs(a.dst, exist_ok=True)
    for i, path in enumerate(sorted(glob.glob(os.path.join(a.src, "*.png")))):
        init = Image.open(path).convert("RGB").resize((1024, 1024))
        g = torch.Generator(device="cpu").manual_seed(a.seed)  # same seed every frame -> less flicker
        img = pipe(prompt=a.prompt, image=init, strength=a.strength,
                   num_inference_steps=a.steps, generator=g).images[0]
        img.save(os.path.join(a.dst, f"frame_{i:04d}.png"))
        print("wrote", i, flush=True)
    # Keep a provenance file next to the outputs: model id + licence, prompt, seed, strength, input source.
    with open(os.path.join(a.dst, "PROVENANCE.txt"), "w") as f:
        f.write(f"model={a.model}\nprompt={a.prompt}\nseed={a.seed}\nstrength={a.strength}\nsrc={a.src}\n")


if __name__ == "__main__":
    main()
