"""Local model files and form capabilities for the Python audio tools."""

import os
import subprocess
from functools import lru_cache
from shutil import which

from audio_releases import AUK, SOULX

COVER_SECONDS = 300
COVER_VOCAL_GAIN_MIN = -12
COVER_VOCAL_GAIN_MAX = 12
COVER_VOCAL_GAIN_DEFAULT = 3
REFERENCE_SECONDS = 15
EDIT_SECONDS = 15

EDIT_TASKS = {
    "lyrics": {
        "label": "Replace lyrics",
        "input": "Isolated singing",
        "fields": ["original", "replacement"],
    },
    "timbre": {
        "label": "Change speech timbre",
        "input": "Spoken audio",
        "fields": ["instruction"],
    },
    "extract": {
        "label": "Extract singing",
        "input": "Song or mixed audio",
        "fields": [],
    },
    "enhance": {"label": "Clean up speech", "input": "Spoken audio", "fields": []},
    "custom": {
        "label": "Custom instruction",
        "input": "Audio clip",
        "fields": ["instruction"],
    },
}

TOOLS = {"cover": SOULX, "audio_edit": AUK}
FILES = {
    SOULX: (
        (
            "Soul-AILab/SoulX-Singer",
            "40493ad90286056c7a9095035164434a79daa8c9",
            "weights",
            ("model-svc.pt",),
        ),
        (
            "Soul-AILab/SoulX-Singer-Preprocess",
            "83dc50289d22a81b1e9998f5b9e111aef7c1fdcd",
            "preprocess",
            (
                "rmvpe/rmvpe.pt",
                "mel-band-roformer-karaoke/config_karaoke_becruily.yaml",
                "mel-band-roformer-karaoke/mel_band_roformer_karaoke_becruily.ckpt",
            ),
        ),
        (
            "openai/whisper-base",
            "e37978b90ca9030d5170a5c07aadb050351a65bb",
            "openai/whisper-base",
            (
                "config.json",
                "preprocessor_config.json",
                "model.safetensors",
            ),
        ),
    ),
    AUK: (
        (
            "tencent/AuK-Flash",
            "575b92f0895f75180bf2cbd35f2e176c5732b8ed",
            "weights",
            (
                "auk_flash.safetensors",
                "config.yaml",
                "vae.safetensors",
            ),
        ),
        (
            "Qwen/Qwen2.5-Omni-3B",
            "f75b40e3da2003cdd6e1829b1f420ca70797c34e",
            "qwen",
            (
                "config.json",
                "generation_config.json",
                "preprocessor_config.json",
                "tokenizer_config.json",
                "tokenizer.json",
                "vocab.json",
                "merges.txt",
                "added_tokens.json",
                "special_tokens_map.json",
                "chat_template.json",
                "spk_dict.pt",
                "model.safetensors.index.json",
                "model-00001-of-00003.safetensors",
                "model-00002-of-00003.safetensors",
                "model-00003-of-00003.safetensors",
            ),
        ),
    ),
}


def model_info(mode, options=None):
    if mode == "cover":
        return {
            "unet": "SoulX-Singer-SVC",
            "lora": "Mel-Band RoFormer"
            if (options or {}).get("source_type") != "vocals"
            else None,
        }
    return {"unet": "AuK-Flash"}


def ffmpeg_path():
    for folder in dict.fromkeys(os.get_exec_path()):
        executable = which("ffmpeg", path=folder)
        if not executable:
            continue
        try:
            if _ffmpeg_works(executable, os.stat(executable).st_mtime_ns):
                return executable
        except OSError:
            continue
    return None


@lru_cache(maxsize=16)
def _ffmpeg_works(executable, _modified):
    try:
        return subprocess.run(
            [executable, "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=2, check=False,
        ).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def runtime_installed(root, model, *, verifying=False):
    directory = root / model
    module = "soulxsinger" if model == SOULX else "src/auk"
    packages = ["torch", "torchaudio", "transformers"]
    if model == AUK:
        packages.append("auk")
    return bool(
        (verifying or not (directory / ".runtime-pending").exists())
        and (directory / ".venv/bin/python").is_file()
        and (directory / "source" / module).is_dir()
        and any(
            all((site / package).is_dir() for package in packages)
            for site in (directory / ".venv/lib").glob("python*/site-packages")
        )
        and ffmpeg_path()
    )


def installed(root, model, *, verifying=False):
    return runtime_installed(root, model, verifying=verifying) and all(
        (root / model / folder / name).is_file()
        for _, _, folder, names in FILES[model]
        for name in names
    )


def presets(root):
    return {
        "cover": {
            "available": installed(root, SOULX),
            "max_seconds": COVER_SECONDS,
            "reference_max_seconds": REFERENCE_SECONDS,
            "vocal_gain_db": {
                "min": COVER_VOCAL_GAIN_MIN,
                "max": COVER_VOCAL_GAIN_MAX,
                "default": COVER_VOCAL_GAIN_DEFAULT,
            },
        },
        "audio_edit": {
            "available": installed(root, AUK),
            "max_seconds": EDIT_SECONDS,
            "tasks": EDIT_TASKS,
        },
    }
