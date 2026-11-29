"""Ming Image 0.2 Design with ComfyUI's native generation and edit samplers."""

from image_models import IMAGE_MODELS, MING_MODEL, picture_size
from .image_runtime import ImageRun, load_reference, picture_models


def generate_image(
    engine, *, prompt, width, height, seed, image_path, thumb_path, on_progress,
    ref_paths=(),
):
    import torch
    from comfy_extras.nodes_advanced_samplers import SamplerLCM
    from comfy_extras.nodes_custom_sampler import (
        BasicGuider,
        BasicScheduler,
        RandomNoise,
        SamplerCustomAdvanced,
    )
    from comfy_extras.nodes_ming import TextEncodeMingImageEdit
    from comfy_extras.nodes_model_advanced import ModelAttentionBackend, ModelSamplingFlux

    settings = IMAGE_MODELS[MING_MODEL]
    with torch.inference_mode(), ImageRun(engine, MING_MODEL, on_progress) as run:
        run.stage("loading")
        model, clip, vae = picture_models(engine, MING_MODEL)
        model = run.node(
            ModelAttentionBackend.execute, model=model, attention="comfy kitchen attention"
        )[0]
        model = run.node(
            ModelSamplingFlux().patch,
            model=model, max_shift=1.15, base_shift=0.5, width=width, height=height,
        )[0]

        run.stage("encoding")
        if ref_paths:
            refs = {}
            for i, path in enumerate(ref_paths, 1):
                image = load_reference(path, preserve_alpha=True)
                rw, rh = (width, height) if i == 1 else picture_size(
                    MING_MODEL, image.shape[2] / image.shape[1]
                )
                image = engine.utils.common_upscale(
                    image.movedim(-1, 1), rw, rh, "area", "disabled"
                ).movedim(1, -1)
                refs[f"image_{i}"] = image
            conditioning = run.node(
                TextEncodeMingImageEdit.execute, clip=clip, prompt=prompt, images=refs, vae=vae,
            )[0]
        else:
            conditioning = run.node(engine.nodes.CLIPTextEncode().encode, clip=clip, text=prompt)[0]
        latent = run.node(engine.nodes.EmptyLatentImage().generate, width=width, height=height, batch_size=1)[0]
        sigmas = run.node(
            BasicScheduler.execute,
            model=model, scheduler=settings["scheduler"], steps=settings["steps"], denoise=1.0,
        )[0]

        run.stage("sampling")
        sampler = (
            run.node(SamplerLCM.execute, s_noise=1.02, s_noise_end=1.0, noise_clip_std=0.0)[0]
            if ref_paths else engine._sampler(settings["sampler"])
        )
        guider = run.node(BasicGuider.execute, model=model, conditioning=conditioning)[0]
        noise = run.node(RandomNoise.execute, noise_seed=seed)[0]
        samples = run.node(
            SamplerCustomAdvanced.execute,
            noise=noise, guider=guider, sampler=sampler, sigmas=sigmas, latent_image=latent,
        )[0]
        run.stage("decoding")
        images = run.node(engine.nodes.VAEDecode().decode, vae=vae, samples=samples)[0]
        return run.save(images, image_path, thumb_path, editing=bool(ref_paths))
