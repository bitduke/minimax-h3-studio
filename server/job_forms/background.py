"""Validate a single image for a prompt-free background removal job."""

from aiohttp import web

from background_models import DEFAULT_MODEL, MODELS
from job_uploads import read_image, save_upload


def background_fields(form, common, settings, *, check_models=None):
    model = form.get("image_model") or DEFAULT_MODEL
    if model not in MODELS:
        raise ValueError("unknown background removal model")
    if len(form.getall("image", [])) > 1 or any(
        isinstance(upload, web.FileField)
        for field in ("last_image", "ref_image", "ref_video", "audio")
        for upload in form.getall(field, [])
    ):
        raise ValueError("background removal takes one image only")
    source = read_image("image", form.get("image"), respect_orientation=True)
    if not source:
        raise ValueError("background removal requires an image")
    if check_models:
        check_models(mode="remove_background", image_model=model)
    return dict(
        mode="remove_background",
        image_model=model,
        prompt=common["prompt"],
        image=save_upload(source, settings.uploads),
        width=source[2][0],
        height=source[2][1],
    )
