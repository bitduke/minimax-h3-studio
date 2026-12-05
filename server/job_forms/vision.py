"""Validate an image and text query for WeVisOne-VL."""

from aiohttp import web

from job_uploads import read_image, save_upload
from vision_models import DEFAULT_MODEL, DEFAULT_TASK, MODELS, TASKS


def vision_fields(form, common, settings, *, check_models=None):
    model = form.get("vision_model") or DEFAULT_MODEL
    if model not in MODELS:
        raise ValueError("unknown vision model")
    task = form.get("vision_task") or DEFAULT_TASK
    if task not in TASKS:
        raise ValueError("unknown vision task")
    if len(form.getall("image", [])) > 1 or any(
        isinstance(upload, web.FileField)
        for field in ("last_image", "ref_image", "ref_video", "audio")
        for upload in form.getall(field, [])
    ):
        raise ValueError("Select by Prompt takes one image only")
    source = read_image("image", form.get("image"), respect_orientation=True)
    if not source:
        raise ValueError("Select by Prompt requires an image")
    if check_models:
        check_models(mode="vision", image_model=model)
    return dict(
        mode="vision", preset=task, image_model=model, prompt=common["prompt"],
        image=save_upload(source, settings.uploads), width=source[2][0], height=source[2][1],
    )
