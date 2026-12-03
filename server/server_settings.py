"""Environment-backed server configuration and data paths; no process-wide mutable state."""

import os
import re
import shlex
from environment_config import read_config
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_SEED = 2**48
MAX_PROMPT = 20000
DURATION_RANGE = (2.0, 15.0)


def _env_flag(name, default=False):
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")
HISTORY_KINDS = {
    "video": ("t2v", "i2v", "fl2v", "r2v", "upscale"),
    "image": ("t2i", "i2i"),
    "music": ("t2m",),
    "3d": ("i23d",),
    "speech": ("tts",),
    "asr": ("asr",),
    "cover": ("cover",),
    "audio_edit": ("audio_edit",),
    "llm": ("llm",),
}


@dataclass(frozen=True)
class ServerSettings:
    comfyui: Path | None
    data: Path
    web_dist: Path
    host: str = "0.0.0.0"
    port: int = 8190
    https_enabled: bool = False
    https_port: int = 8443
    tls_hosts: tuple = ()
    audio_cpp_dir: Path | None = None
    audio_cpp_port: int = 8191
    audio_cpp_threads: int = 8
    audio_cpp_timeout: int = 1800
    audio_cpp_instances: int = 1
    audio_tools_dir: Path | None = None
    strata_dir: Path | None = None
    strata_config: Path | None = None
    strata_port: int = 8192
    strata_parallel: int = 8
    strata_concurrency: int = 16
    strata_timeout: int = 1800
    comfy_args: tuple = ("--enable-triton-backend", "--use-sage-attention")
    python: Path | None = None
    pip_index: str = ""

    @classmethod
    def from_env(cls):
        try:
            config = read_config()
        except (OSError, ValueError):
            config = {}  # The Environment page reports a damaged configuration.

        def value(name, variable, default=None):
            return config.get(name, os.environ.get(variable) or default)

        def path(name, variable, default=None, *, executable=False):
            raw = value(name, variable, default)
            if not raw:
                return None
            target = Path(raw).expanduser().absolute()
            # Resolving a virtualenv's Python symlink would leave that environment.
            return target if executable else target.resolve()

        return cls(
            comfyui=path("comfyui", "H3_COMFYUI"),
            data=path("data", "H3_DATA", ROOT / "data"),
            web_dist=Path(os.environ.get("H3_WEB_DIST") or (ROOT / "web_dist" if (ROOT / "web_dist").is_dir() else ROOT / "web/dist")).expanduser().resolve(),
            host=os.environ.get("H3_HOST", "0.0.0.0"),
            port=int(os.environ.get("H3_PORT", "8190")),
            https_enabled=config.get("https_enabled", _env_flag("H3_HTTPS", False)),
            https_port=int(value("https_port", "H3_HTTPS_PORT", 8443)),
            tls_hosts=tuple(h for h in re.split(r"[\s,]+", os.environ.get("H3_TLS_HOSTS", "").strip()) if h),
            audio_cpp_dir=path("audio_cpp_dir", "H3_AUDIOCPP_DIR"),
            audio_cpp_port=int(os.environ.get('H3_AUDIOCPP_PORT', '8191')),
            audio_cpp_threads=int(os.environ.get('H3_AUDIOCPP_THREADS', '8')),
            audio_cpp_timeout=int(os.environ.get('H3_AUDIOCPP_TIMEOUT', '1800')),
            audio_cpp_instances=int(os.environ.get('H3_AUDIOCPP_INSTANCES', '1')),
            audio_tools_dir=path("audio_tools_dir", "H3_AUDIO_TOOLS_DIR"),
            strata_dir=path("strata_dir", "H3_STRATA_DIR"),
            strata_config=path("strata_config", "H3_STRATA_CONFIG"),
            strata_port=int(os.environ.get("H3_STRATA_PORT", "8192")),
            strata_parallel=int(os.environ.get("H3_STRATA_PARALLEL", "8")),
            strata_concurrency=int(os.environ.get("H3_STRATA_CONCURRENCY", "16")),
            strata_timeout=int(os.environ.get("H3_STRATA_TIMEOUT", "1800")),
            python=path("python", "H3_PYTHON", executable=True),
            pip_index=value("pip_index", "PIP_INDEX_URL", "") or "",
            comfy_args=tuple(
                shlex.split(
                    os.environ.get(
                        "H3_COMFY_ARGS", "--enable-triton-backend --use-sage-attention"
                    )
                )
            ),
        )

    @property
    def videos(self):
        return self.data / "videos"

    @property
    def pictures(self):
        return self.data / "pictures"

    @property
    def music(self):
        return self.data / "music"

    @property
    def audio_root(self):
        return self.audio_cpp_dir or (self.comfyui.parent / "audio_cpp" if self.comfyui else self.data / "audio_cpp_runtime")

    @property
    def speech(self):
        return self.data / "speech"

    @property
    def audio_tools(self):
        return self.audio_tools_dir or self.data / "audio_tools"

    @property
    def transcripts(self):
        return self.data / "transcripts"

    @property
    def llm(self):
        return self.data / "llm"

    @property
    def thumbs(self):
        return self.data / "thumbs"

    @property
    def uploads(self):
        return self.data / "uploads"

    @property
    def models3d(self):
        return self.data / "models3d"

    @property
    def tls_dir(self):
        return self.data / "tls"

    def prepare_directories(self):
        for path in (
            self.data,
            self.videos,
            self.pictures,
            self.music,
            self.thumbs,
            self.uploads,
            self.models3d,
            self.speech,
            self.transcripts,
            self.llm,
        ):
            path.mkdir(parents=True, exist_ok=True)
