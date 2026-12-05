"""Use ComfyUI's native WeVisOne-VL node for single-image grounding and cutouts."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from engine_errors import Canceled
from vision_models import MODELS


def analyze_image(engine, *, model, task, query, source_path, output_dir, on_progress):
    import numpy as np
    import torch
    from PIL import Image, ImageChops, ImageOps
    from comfy_extras.nodes_wevisone import WeVisOneDetect

    filename = MODELS[model]["file"]
    with torch.inference_mode():
        cached_model, clip = engine._vision or (None, None)
        if cached_model != model:
            on_progress("loading", 0)
            if clip is not None:
                engine.mm.unload_model_and_clones(clip.patcher)
                engine._vision = None
                del clip
            clip = engine.nodes.CLIPLoader().load_clip(
                clip_name=filename, type="stable_diffusion", device="default",
            )[0]
            engine._vision = (model, clip)
        engine._check()

        with Image.open(source_path) as source:
            image = ImageOps.exif_transpose(source).convert("RGBA")
        rgb = Image.new("RGB", image.size, "white")
        source_alpha = image.getchannel("A")
        rgb.paste(image, mask=source_alpha)
        # Bound the temporary per-instance tensors. Exports and coordinates retain source dimensions.
        rgb.thumbnail((1536, 1536), Image.Resampling.LANCZOS)
        pixels = torch.from_numpy(np.array(rgb)).float().div_(255).unsqueeze(0)

        engine._check()
        on_progress("analyzing", 0)
        segment = task == "segmentation"
        try:
            masks, frames, _, answer = WeVisOneDetect.execute(
                clip=clip, image=pixels, task=task, query=query, individual_masks=segment,
            )
        except engine.mm.InterruptProcessingException as exc:
            raise Canceled() from exc
        finally:
            engine._after_node()
        engine._check()
        if frames[0] and segment:
            masks = masks.cpu()
        del pixels

        on_progress("saving", 0)
        output_dir.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".vision-", dir=output_dir.parent) as temporary:
            folder = Path(temporary) / "result"
            folder.mkdir()

            def write_cutout(alpha, mask_file, picture_file):
                alpha.save(folder / mask_file)
                cutout = image.copy()
                cutout.putalpha(alpha)
                cutout.save(folder / picture_file)

            objects = []
            combined = None
            masked_objects = []
            scale_x, scale_y = image.width / rgb.width, image.height / rgb.height
            for index, box in enumerate(frames[0]):
                engine._check()
                x1 = max(0, box["x"] * scale_x)
                y1 = max(0, box["y"] * scale_y)
                x2 = min(image.width, (box["x"] + box["width"]) * scale_x)
                y2 = min(image.height, (box["y"] + box["height"]) * scale_y)
                if x2 <= x1 or y2 <= y1:
                    continue
                obj = {
                    "id": len(objects) + 1, "label": box["label"],
                    "x": round(x1, 2), "y": round(y1, 2),
                    "width": round(x2 - x1, 2), "height": round(y2 - y1, 2),
                }
                objects.append(obj)
                if segment and index < len(masks):
                    alpha = masks[index].float().clamp(0, 1).mul_(255).round_().byte().numpy()
                    alpha = Image.fromarray(alpha).resize(image.size, Image.Resampling.BILINEAR)
                    alpha = ImageChops.multiply(alpha, source_alpha)
                    if alpha.getbbox():
                        number = obj["id"]
                        obj.update(mask=f"mask-{number}.png", picture=f"object-{number}.png")
                        write_cutout(alpha, obj["mask"], obj["picture"])
                        masked_objects.append(obj)
                        combined = ImageChops.lighter(combined, alpha) if combined is not None else alpha

            report = {"task": task, "objects": objects, "text": answer, "json": "objects.json"}
            if len(masked_objects) == 1:
                report.update(mask=masked_objects[0]["mask"], picture=masked_objects[0]["picture"])
            elif combined is not None:
                report.update(mask="mask.png", picture="cutout.png")
                write_cutout(combined, report["mask"], report["picture"])
            with (folder / report["json"]).open("w", encoding="utf-8") as fp:
                json.dump({"width": image.width, "height": image.height, "query": query, **report}, fp, ensure_ascii=False, indent=2)
            engine._check()
            folder.replace(output_dir)
    return {"models": {"unet": filename}, "vision": report}
