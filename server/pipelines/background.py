"""Run ComfyUI's BiRefNet v2 nodes and save the foreground as an RGBA PNG."""

from background_models import MODELS


def remove_background(engine, *, model, source_path, image_path, thumb_path, on_progress):
    import numpy as np
    import torch
    from PIL import Image, ImageOps
    from comfy_extras.nodes_bg_removal import LoadBackgroundRemovalModel, RemoveBackground

    filename = MODELS[model]["file"]
    with torch.inference_mode():
        cached_model, background = engine._background or (None, None)
        if cached_model != model:
            on_progress("loading", 0)
            if background is not None:
                engine.mm.unload_model_and_clones(background.patcher)
                engine._background = None
                del background
            background = LoadBackgroundRemovalModel.execute(bg_removal_name=filename)[0]
            engine._background = (model, background)
        engine._check()

        on_progress("reading_image", 0)
        with Image.open(source_path) as source:
            image = ImageOps.exif_transpose(source).convert("RGBA")
        rgb = torch.from_numpy(np.array(image.convert("RGB"))).float().div_(255).unsqueeze(0)
        engine._check()

        on_progress("segmenting", 0)
        try:
            mask = RemoveBackground.execute(bg_removal_model=background, image=rgb)[0]
        finally:
            # Release DINOv3's DynamicVRAM prefetch queue if inference was interrupted.
            engine._after_node()
        engine._check()

        on_progress("saving", 0)
        alpha = mask[0].detach().float().cpu().clamp_(0, 1).numpy()
        source_alpha = np.asarray(image.getchannel("A"))
        image.putalpha(Image.fromarray(np.rint(alpha * source_alpha).astype(np.uint8)))
        preview = image.copy()
        preview.thumbnail((640, 640))
        background_preview = Image.new("RGB", preview.size, "white")
        background_preview.paste(preview, mask=preview.getchannel("A"))
        engine._check()
        image.save(image_path)
        background_preview.save(thumb_path, quality=85)
    return {"models": {"unet": filename}, "width": image.width, "height": image.height}
