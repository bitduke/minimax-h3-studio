#!/usr/bin/env bash
# Install the runtime layers of the Studio image.
set -euo pipefail

if [[ -s /run/secrets/github_mirror ]]; then
  github_mirror=$(< /run/secrets/github_mirror)
  export GIT_CONFIG_COUNT=1
  export GIT_CONFIG_KEY_0="url.${github_mirror%/}/.insteadOf"
  export GIT_CONFIG_VALUE_0="https://github.com/"
fi

if [[ -s /run/secrets/python_wheels ]]; then
  export UV_FIND_LINKS="$(< /run/secrets/python_wheels)"
fi

checkout() {
  local repo=$1 revision=$2 directory=$3
  git init -q "$directory"
  git -C "$directory" -c http.version=HTTP/1.1 fetch --depth=1 "$repo" "$revision"
  git -C "$directory" checkout -q --detach FETCH_HEAD
}

case "${1:-}" in
  kitchen)
    git -c http.version=HTTP/1.1 clone --branch v0.2.41 --depth 1 \
      --recurse-submodules --shallow-submodules \
      https://github.com/Comfy-Org/comfy-kitchen.git /tmp/comfy-kitchen
    python3 -m venv /tmp/build-venv
    CUDA_HOME=/usr/local/cuda-12.8 COMFY_CUDA_ARCHS="$CUDA_ARCHS" \
      MAX_JOBS="$BUILD_JOBS" CMAKE_BUILD_PARALLEL_LEVEL="$BUILD_JOBS" \
      /tmp/build-venv/bin/pip wheel /tmp/comfy-kitchen --no-deps -w /wheels
    ;;
  comfy)
    checkout https://github.com/Comfy-Org/ComfyUI.git \
      2f8943324e1eae89a5ee6c7db93602299246b5f1 /opt/ComfyUI
    checkout https://github.com/larryvrh/ComfyUI-MiniMax-H3-Turbo.git \
      77bfa67575b14e3be6214f1747732e540c68b5dd /opt/ComfyUI/custom_nodes/ComfyUI-MiniMax-H3-Turbo
    cd /opt/ComfyUI
    python3 -m venv /opt/studio-venv
    python=/opt/studio-venv/bin/python
    uv pip install --python "$python" --torch-backend=cu128 \
      torch==2.11.0+cu128 torchvision==0.26.0+cu128 torchaudio==2.11.0+cu128
    # Studio calls ComfyUI's nodes without running its UI. Install the CUDA wheel separately.
    sed -E '/^comfyui-(frontend-package|workflow-templates|embedded-docs)==/d; /^comfy-kitchen==/d' \
      requirements.txt >/tmp/comfy-requirements.txt
    uv pip install --python "$python" \
      -r /tmp/comfy-requirements.txt sageattention 'Pillow>=10,<13'
    "$python" - <<'PY'
from pathlib import Path

path = Path("comfy/quant_ops.py")
source = path.read_text()
original = 'if cuda_version < (13,):\n            ck.registry.disable("cuda")'
patched = 'if cuda_version < (13,) and not ck.list_backends().get("cuda", {}).get("available"):'
assert source.count(original) == 1, "Update the comfy_kitchen patch for this ComfyUI revision"
path.write_text(source.replace(original, patched + '\n            ck.registry.disable("cuda")'))
PY
    # Upstream ships empty model folders as placeholders.
    rm -r models
    ;;
  audio)
    PYTHONPATH=server:scripts python3 - <<'PY'
from pathlib import Path

from audio_releases import RUNTIME_NAME, RUNTIME_SHA256, RUNTIME_URL
from model_download import fetch_file
from prepare_audio_runtime import install_runtime

root = Path("/opt/audio-cpp")
mirror = Path("/run/secrets/audio_runtime_url")
url = mirror.read_text().strip() if mirror.is_file() else RUNTIME_URL
fetch_file([url], root / "packages" / RUNTIME_NAME, RUNTIME_SHA256)
install_runtime(root)
PY
    rm -r /opt/audio-cpp/packages
    UV_CACHE_DIR=/tmp/audio-wheel-cache UV_LINK_MODE=hardlink \
      python3 scripts/prepare_audio_tools.py --runtime-only --root /opt/audio-tools
    rm -rf /tmp/audio-wheel-cache
    ;;
  model-paths)
    ln -s /models/comfyui /opt/ComfyUI/models
    ln -s /models/audio_cpp /opt/audio-cpp/models
    PYTHONPATH=server python3 - <<'PY'
from pathlib import Path

from audio_tools_catalog import FILES

for tool, bundles in FILES.items():
    for _, _, folder, _ in bundles:
        target = Path("/models/audio_tools") / tool / folder
        target.mkdir(parents=True, exist_ok=True)
        link = Path("/opt/audio-tools") / tool / folder
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target, target_is_directory=True)
PY
    ;;
  *)
    echo "Usage: $0 {kitchen|comfy|audio|model-paths}" >&2
    exit 2
    ;;
esac
