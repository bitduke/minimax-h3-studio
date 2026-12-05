"""Image-to-3D input validation and job options."""

from aiohttp import web


from job_uploads import read_image, save_upload
from mesh_models import MESH_MODELS, PIXAL3D


def mesh_fields(form, common, settings, *, check_models=None):
    model = form.get("mesh_model") or PIXAL3D
    if model not in MESH_MODELS:
        raise ValueError("unknown 3D model")
    prompt = common["prompt"] if form.get("prompt") else f"{MESH_MODELS[model]['label']} image to 3D"
    first = read_image("image", form.get("image"), respect_orientation=True)
    last = read_image("last_image", form.get("last_image"))
    refs = [
        r for u in form.getall("ref_image", []) if (r := read_image("ref_image", u))
    ]
    if not first:
        raise ValueError("3D generation requires an image")
    if (
        last
        or refs
        or len(form.getall("image", [])) > 1
        or any(isinstance(form.get(f), web.FileField) for f in ("ref_video", "audio"))
    ):
        raise ValueError("3D generation takes one image only")
    try:
        mesh_resolution = int(form.get("mesh_resolution") or 1024)
        texture_size = int(form.get("texture_size") or 2048)
    except ValueError:
        raise ValueError("mesh_resolution and texture_size must be integers")
    if mesh_resolution not in (1024, 1536) or texture_size not in (1024, 2048, 4096):
        raise ValueError("unsupported mesh resolution or texture size")
    remove_background = str(form.get("remove_background", "true")).lower()
    if remove_background not in ("true", "false"):
        raise ValueError("remove_background must be true or false")
    if check_models:
        check_models(mode="i23d", mesh_model=model)
    image_name = save_upload(first, settings.uploads)
    options = {
        "resolution": mesh_resolution,
        "texture_size": texture_size,
        "remove_background": remove_background == "true",
    }
    if model != PIXAL3D:
        options["mesh_model"] = model
    return dict(
        mode="i23d",
        prompt=prompt,
        image=image_name,
        seed=common["seed"],
        width=first[2][0],
        height=first[2][1],
        refs=[],
        mesh_options=options,
    )
