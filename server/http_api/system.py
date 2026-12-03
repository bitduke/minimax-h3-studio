"""System endpoints."""

import asyncio
import logging
from pathlib import Path
import tempfile
from aiohttp import web
from engine_errors import MemoryPressure, QueueBusy
from image_models import IMAGE_MODELS, picture_size
from audio_tools_catalog import presets as audio_tools_presets
from audio_catalog import SPEECH_MODELS, ASR_MODELS, LANGUAGES, OMNI_INSTRUCTION_GROUPS
from job_forms.audio import base_options, media_upload
from model_catalog import (
    ASPECT_RATIOS,
    DEFAULT_LORAS,
    GROUPS,
    LORAS,
    LORA_STRENGTH_RANGE,
    MAX_REFS,
    MAX_REF_VIDEOS,
    MUSIC_DURATION_RANGE,
    RESOLUTIONS,
    SAMPLERS,
    STEPS_RANGE,
    RELAYVSR_MAX_SHORT_SIDE,
    UPSCALERS,
    upscale_targets,
    canvas_size,
    fixed_sampling,
    image_model_info,
    image_size,
    model_info,
    music_model_info,
    pixal_model_info,
    upscale_model_info,
)
from server_settings import DURATION_RANGE

log = logging.getLogger("h3")


async def health(request):
    worker = request.app["worker"]
    settings = request.app["settings"]
    return web.json_response(
        {
            "state": worker.state,
            "load_error": worker.load_error,
            "running": worker.running_id,
            "family": worker.engine.family,
            "unet": worker.engine.unet,
            "loaded_models": [
                label
                for attr, label in (
                    ("_picture_models", IMAGE_MODELS.get(getattr(worker.engine, "_picture_model", None), {}).get("label", "Picture model")),
                    ("_music", "MiniMax Music 3"),
                    ("_pixal", "Pixal3D"),
                    ("_relayvsr", "RelayVSR"),
                )
                if getattr(worker.engine, attr, None) is not None
            ],
            "queued": len(request.app["store"].queued_ids()),
            "dictating": worker.dictating,
            "loaded_at": worker.loaded_at,
            "audio_cpp": worker.engine.audio_cpp.status if getattr(worker.engine, "audio_cpp", None) else None,
            "llm": worker.engine.llm.status if getattr(worker.engine, "llm", None) else None,
            "memory": dict(worker.engine.memory.status) if hasattr(worker.engine, "memory") else None,
            "transport": {
                "http_port": settings.port,
                "https_port": settings.https_port if settings.https_enabled else None,
                "ca_url": "/ca.crt" if settings.https_enabled else None,
            },
        }
    )


async def ca_cert(request):
    settings = request.app["settings"]
    path = settings.tls_dir / "ca.crt"
    if not settings.https_enabled or not path.is_file():
        raise web.HTTPNotFound()
    return web.Response(
        body=path.read_bytes(),
        headers={
            "Content-Type": "application/x-x509-ca-cert",
            "Content-Disposition": 'inline; filename="minimax-h3-studio-ca.crt"',
            "Cache-Control": "no-store",
        },
    )


async def presets(request):
    return web.json_response(
        {
            "audio_tools": audio_tools_presets(request.app["settings"].audio_tools),
            "resolutions": [
                {
                    "id": k,
                    "sizes": {a: canvas_size(k, r) for a, r in ASPECT_RATIOS.items()},
                }
                for k in RESOLUTIONS
            ],
            "groups": [{"id": k, "label": v} for k, v in GROUPS.items()],
            "loras": [
                {
                    "id": k,
                    "group": v["group"],
                    "family": v["family"],
                    "label": v["label"],
                    "steps": v["steps"],
                    "fixed": fixed_sampling(k),
                    "resolutions": v["resolutions"],
                    "models": model_info(k),
                }
                for k, v in LORAS.items()
            ],
            "default_loras": DEFAULT_LORAS,
            "aspect_ratios": list(ASPECT_RATIOS),
            "duration_range": DURATION_RANGE,
            "max_refs": MAX_REFS,
            "max_ref_videos": MAX_REF_VIDEOS,
            "lora_strength_range": LORA_STRENGTH_RANGE,
            "samplers": SAMPLERS,
            "steps_range": STEPS_RANGE,
            "mesh": {
                "resolutions": [1024, 1536],
                "texture_sizes": [1024, 2048, 4096],
                "models": pixal_model_info(),
            },
            "image": {
                "sizes": {a: image_size(r) for a, r in ASPECT_RATIOS.items()},
                "models": image_model_info(),
                "default_model": "moss",
                "choices": [{"id": key, "label": p["label"], "max_refs": p["max_refs"],
                             "edit": bool(p["max_refs"]), "models": image_model_info(key),
                             "edit_follows_input": p.get("edit_follows_input", False),
                             "edit_sampler": p.get("edit_sampler", p["sampler"]) if p["max_refs"] else None,
                             "sizes": {a: picture_size(key, ratio) for a, ratio in ASPECT_RATIOS.items()}}
                            for key, p in IMAGE_MODELS.items()],
            },
            "speech": {"instruction_groups": OMNI_INSTRUCTION_GROUPS, "models": [{"id": k, **v} for k, v in SPEECH_MODELS.items()], "languages": LANGUAGES, "reference_seconds": [0.2, 30]},
            "asr": {"models": [{"id": k, **v} for k, v in ASR_MODELS.items()], "languages": LANGUAGES, "max_seconds": 7200},
            "llm": {"model": request.app["worker"].engine.llm.model, "concurrency": request.app["settings"].strata_concurrency}
            if getattr(request.app["worker"].engine, "llm", None) else None,
            "music": {
                "duration_range": MUSIC_DURATION_RANGE,
                "default_duration": 120,
                "models": music_model_info(),
            },
            "upscale": {
                "targets": upscale_targets(),
                "relayvsr_max_short_side": RELAYVSR_MAX_SHORT_SIDE,
                "upscalers": [
                    {
                        "id": k,
                        "label": v["label"],
                        "targets": upscale_targets(k),
                        "models": upscale_model_info(k),
                    }
                    for k, v in UPSCALERS.items()
                ],
            },
        }
    )


async def unload(request):
    """Free the GPU for another program while idle; the next job reloads its models."""
    worker = request.app["worker"]
    if worker.state != "ready":
        return web.json_response({"error": f"the engine is {worker.state}"}, status=503)
    if not worker.is_idle():
        return web.json_response({"error": "jobs are running or queued"}, status=409)
    try:
        result = await asyncio.wrap_future(worker.call_if_idle(worker.engine.unload))
    except QueueBusy as exc:
        return web.json_response({"error": str(exc)}, status=409)
    log.info("models unloaded %s", result)
    return web.json_response(result)


DICTATE_MAX_SECONDS = 300
DICTATE_SUFFIXES = {
    ".wav",
    ".webm",
    ".mp4",
    ".m4a",
    ".ogg",
    ".opus",
    ".mp3",
    ".flac",
    ".aac",
}


async def dictate(request):
    """Direct Qwen3-ASR voice recognition for prompt input; allowed only while the queue is idle."""
    worker = request.app["worker"]
    if worker.state != "ready":
        return web.json_response({"error": f"the engine is {worker.state}"}, status=503)
    if not worker.is_idle():
        message = (
            "voice input is already in progress"
            if worker.dictating
            else "voice input is only available when the queue is idle"
        )
        return web.json_response({"error": message}, status=409)
    form = await request.post()
    upload = form.get("audio") if isinstance(form.get("audio"), web.FileField) else form.get("media")
    try:
        language = base_options(form)["language"]
        media_upload(upload, max_seconds=DICTATE_MAX_SECONDS)
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=400)
    raw_bytes = upload.file.read()
    if not raw_bytes:
        return web.json_response({"error": "the uploaded audio is empty"}, status=400)
    suffix = Path(upload.filename or "").suffix.lower()
    if suffix not in DICTATE_SUFFIXES:
        suffix = ".audio"

    def run():
        with tempfile.TemporaryDirectory(prefix="dictate-upload-") as temp:
            source = Path(temp) / f"recording{suffix}"
            source.write_bytes(raw_bytes)
            return worker.engine.dictate(source_path=source, language=language)

    try:
        future = worker.call_if_idle(
            run,
            busy_error="voice input is only available when the queue is idle",
            mark_dictating=True,
        )
        result = await asyncio.wrap_future(future)
    except QueueBusy as exc:
        return web.json_response({"error": str(exc)}, status=409)
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=400)
    except (MemoryPressure, RuntimeError) as exc:
        return web.json_response({"error": str(exc)}, status=503)
    log.info("dictation done %.2fs -> %d chars", result.get("seconds", 0), len(result.get("text", "")))
    return web.json_response(result)
