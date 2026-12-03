"""Validate and persist source audio and model-specific edit options."""

from aiohttp import web
from audio_tools_catalog import (
    AUK,
    COVER_SECONDS,
    COVER_VOCAL_GAIN_DEFAULT,
    COVER_VOCAL_GAIN_MAX,
    COVER_VOCAL_GAIN_MIN,
    EDIT_SECONDS,
    EDIT_TASKS,
    REFERENCE_SECONDS,
    SOULX,
    installed,
)

from job_forms.audio import media_upload, save_media


def require_model(settings, model):
    if not installed(settings.audio_tools, model):
        raise ValueError(
            f"{model} is unavailable. Prepare it on the Studio server first."
        )


def audio_input(form, name, label, maximum, minimum=0.2):
    upload = form.get(name)
    if not isinstance(upload, web.FileField):
        raise ValueError(f"{label} is required")  # noqa: TRY004 - submission validation returns HTTP 400.
    try:
        seconds = media_upload(upload, max_seconds=maximum)
    except ValueError as exc:
        raise ValueError(f"{label}: {exc}") from exc
    if seconds < minimum:
        raise ValueError(f"{label} must be at least {minimum:g} seconds")
    return upload, seconds


def name_of(upload):
    return (upload.filename or "Audio").replace("\\", "/").rsplit("/", 1)[-1][:240]


def cover_fields(form, common, settings, *, check_models=None):
    if check_models:
        check_models(mode="cover")
    else:
        require_model(settings, SOULX)
    source_type = form.get("source_type") or "mix"
    if source_type not in ("mix", "vocals"):
        raise ValueError("Choose a full mix or isolated vocals")
    options = {"source_type": source_type}
    if source_type == "mix":
        try:
            gain = float(form.get("vocal_gain_db", COVER_VOCAL_GAIN_DEFAULT))
        except (TypeError, ValueError):
            raise ValueError("Vocal gain must be a number in dB") from None
        if not COVER_VOCAL_GAIN_MIN <= gain <= COVER_VOCAL_GAIN_MAX:
            raise ValueError(
                f"Vocal gain must be between {COVER_VOCAL_GAIN_MIN} and {COVER_VOCAL_GAIN_MAX} dB"
            )
        options["vocal_gain_db"] = gain
    source, seconds = audio_input(
        form, "media", "Source song", COVER_SECONDS, minimum=1
    )
    reference, _ = audio_input(
        form, "voice_audio", "Reference singing", REFERENCE_SECONDS, minimum=2
    )
    source_name = save_media(source, settings.uploads)
    try:
        reference_name = save_media(reference, settings.uploads)
    except Exception:
        (settings.uploads / source_name).unlink(missing_ok=True)
        raise
    return {
        "mode": "cover",
        "prompt": name_of(source),
        "seed": common["seed"],
        "duration": seconds,
        "audio_model": SOULX,
        "input_media": source_name,
        "refs": [],
        "audio_options": {
            **options,
            "source_name": name_of(source),
            "reference_media": reference_name,
            "reference_name": name_of(reference),
        },
    }


def edit_fields(form, common, settings, *, check_models=None):
    if check_models:
        check_models(mode="audio_edit")
    else:
        require_model(settings, AUK)
    task = form.get("edit_task") or "lyrics"
    if task not in EDIT_TASKS:
        raise ValueError("Unknown AuK editing task")
    options = {"edit_task": task}
    for field in EDIT_TASKS[task]["fields"]:
        value = form.get(field)
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > 1000:
            raise ValueError(f"Enter {field} text up to 1000 characters")
        options[field] = value.strip()
    if task == "lyrics":
        instruction = f'Change "{options["original"]}" to "{options["replacement"]}" in the vocal recording.'
    elif task == "timbre":
        instruction = f'Keep the spoken content unchanged and change the timbre to: "{options["instruction"]}".'
    elif task == "extract":
        instruction = "Keep only the singing voice and remove everything else."
    elif task == "enhance":
        instruction = "Restore natural, clear speech by removing noise and reverberation while preserving the speaker and content."
    else:
        instruction = options["instruction"]

    source, seconds = audio_input(form, "media", "Source audio", EDIT_SECONDS)
    options["source_name"] = name_of(source)
    if isinstance(form.get("voice_audio"), web.FileField):
        raise ValueError("AuK editing takes one source clip")  # noqa: TRY004 - submission validation returns HTTP 400.
    return {
        "mode": "audio_edit",
        "prompt": instruction,
        "seed": common["seed"],
        "duration": seconds,
        "audio_model": AUK,
        "input_media": save_media(source, settings.uploads),
        "refs": [],
        "audio_options": options,
    }
