#!/usr/bin/env python3
"""Prepare standalone SoulX-Singer-SVC and AuK-Flash CUDA environments."""

import argparse
import fcntl
import os
import subprocess
import sys
from pathlib import Path
from shutil import which

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from audio_releases import AUK, SOULX

SOURCES = {
    SOULX: ("Soul-AILab/SoulX-Singer", "81aeb3ae772c70093c3de74dc23c92d983801ae4"),
    AUK: ("Tencent-Hunyuan/AuK", "1f3eb5320b82682468eb7c4b3fd6e625075bc1c6"),
}
TORCH = ("torch==2.7.1", "torchaudio==2.7.1", "torchvision==0.22.1")
SOULX_DEPS = (
    "numpy==1.26.4",
    "transformers==4.41.2",
    "accelerate==1.11.0",
    "librosa==0.11.0",
    "soundfile==0.13.1",
    "scipy==1.15.3",
    "omegaconf==2.3.0",
    "einops==0.8.2",
    "rotary_embedding_torch==0.8.9",
    "beartype==0.22.9",
    "ml_collections==1.1.0",
    "loralib==0.1.2",
    "matplotlib==3.10.8",
    "wandb==0.24.2",
)
RUNTIME_IMPORTS = {
    SOULX: "from cli.inference_svc import build_model; from preprocess.tools.f0_extraction import F0Extractor; "
    "from preprocess.tools.vocal_separation.model import VocalSeparator",
    AUK: "from auk.infer.infer_auk import AukInfer, save_audio; "
    "from transformers import Qwen2_5OmniProcessor",
}
MODEL_IMPORTS = {
    SOULX: "from transformers import WhisperFeatureExtractor; WhisperFeatureExtractor.from_pretrained('openai/whisper-base')",
    AUK: "Qwen2_5OmniProcessor.from_pretrained('./qwen')",
}


def run(*command, cwd=None, env=None):
    subprocess.run(command, cwd=cwd, env=env, check=True)


def uv_executable():
    for path in (which("uv"), Path(sys.executable).parent / "uv", Path.home() / ".local/bin/uv"):
        if path and Path(path).is_file() and os.access(path, os.X_OK):
            return str(path)
    return None


def prepare(root, model, uv, *, runtime_only=False):
    directory = root / model
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".prepare.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        pending = directory / ".runtime-pending"
        pending.touch()
        prepare_environment(root, model, uv, directory)
        if runtime_only:
            smoke_test(directory, RUNTIME_IMPORTS[model])
            print(f"Runtime ready: {model} ({directory})", flush=True)
        else:
            download_weights(directory, model)
            verify(root, model, preparing=True)
        pending.unlink()


def prepare_environment(root, model, uv, directory):
    env = {
        **os.environ,
        "UV_CACHE_DIR": os.environ.get("UV_CACHE_DIR", str(root / ".uv-cache")),
    }
    if env.get("PIP_INDEX_URL"):
        env.setdefault("UV_DEFAULT_INDEX", env["PIP_INDEX_URL"])
    python = directory / ".venv/bin/python"
    if not python.is_file():
        run(uv, "venv", "--python", sys.executable, str(directory / ".venv"), env=env)
    pip = (uv, "pip", "install", "--python", str(python))
    run(*pip, "--torch-backend=cu128", *TORCH, env=env)

    source = directory / "source"
    repo, revision = SOURCES[model]
    if not (source / ".git").is_dir():
        run("git", "init", "-q", str(source))
    current = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=source,
        capture_output=True,
        text=True,
        check=False,
    )
    if current.stdout.strip() != revision:
        run(
            "git",
            "-c",
            "http.version=HTTP/1.1",
            "fetch",
            "--depth=1",
            f"https://github.com/{repo}.git",
            revision,
            cwd=source,
        )
        run("git", "checkout", "--detach", "FETCH_HEAD", cwd=source)

    if model == SOULX:
        run(*pip, *SOULX_DEPS, env=env)
    else:
        run(
            *pip,
            str(source),
            "transformers==4.57.6",
            "soundfile==0.13.1",
            "librosa==0.11.0",
            env=env,
        )
    run(uv, "pip", "check", "--python", str(python), env=env)


def download_weights(directory, model):
    from audio_tools_catalog import FILES

    python = directory / ".venv/bin/python"
    for repo, revision, folder, names in FILES[model]:
        names = [name for name in names if not (directory / folder / name).is_file()]
        if not names:
            continue
        run(
            str(python),
            "-c",
            "from huggingface_hub import snapshot_download; import sys; "
            "snapshot_download(repo_id=sys.argv[1], revision=sys.argv[2], local_dir=sys.argv[3], "
            "allow_patterns=sys.argv[4:], max_workers=3)",
            repo,
            revision,
            str(directory / folder),
            *names,
        )


def smoke_test(directory, code):
    run(
        str(directory / ".venv/bin/python"),
        "-c",
        code,
        cwd=directory,
        env={
            **os.environ,
            "PYTHONPATH": str(directory / "source"),
            "HF_HUB_OFFLINE": "1",
            "PYTHONNOUSERSITE": "1",
        },
    )


def verify(root, model, *, preparing=False):
    from audio_tools_catalog import installed

    if not installed(root, model, verifying=preparing):
        raise SystemExit(
            f"Missing {model} source, environment, weights, or ffmpeg under {root}"
        )
    directory = root / model
    smoke_test(directory, f"{RUNTIME_IMPORTS[model]}; {MODEL_IMPORTS[model]}")
    print(f"Ready: {model} ({directory})", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Defaults to H3_AUDIO_TOOLS_DIR or H3_DATA/audio_tools",
    )
    parser.add_argument("--only", choices=SOURCES, nargs="+", metavar="MODEL")
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--check",
        action="store_true",
        help="Check files and imports without installing",
    )
    action.add_argument(
        "--runtime-only",
        action="store_true",
        help="Install only source and Python dependencies, without model downloads",
    )
    args = parser.parse_args()
    root = (
        (
            args.root
            or Path(
                os.environ.get("H3_AUDIO_TOOLS_DIR")
                or Path(os.environ.get("H3_DATA", ROOT / "data")) / "audio_tools"
            )
        )
        .expanduser()
        .resolve()
    )
    uv = uv_executable()
    if not args.check and not ((3, 10) <= sys.version_info[:2] <= (3, 12)):
        parser.error("run preparation with Python 3.10, 3.11, or 3.12")
    if not args.check:
        if args.runtime_only:
            ffmpeg = which("ffmpeg")
        else:
            from audio_tools_catalog import ffmpeg_path

            ffmpeg = ffmpeg_path()
        if not uv or not which("git") or not ffmpeg:
            parser.error("install uv, git and ffmpeg before preparing audio tools")
    for model in args.only or SOURCES:
        if args.check:
            verify(root, model)
        else:
            prepare(root, model, str(uv), runtime_only=args.runtime_only)


if __name__ == "__main__":
    main()
