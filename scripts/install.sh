#!/usr/bin/env bash
# Prepare a bare GPU machine for MiniMax-H3 Studio: system packages, NVIDIA driver, Python environment,
# ComfyUI, PyTorch, ComfyUI's requirements, the triton / SageAttention speedups, comfy_kitchen's CUDA
# backend, the larryvrh node. Model files are optional. Run it on the GPU machine itself, or from your own machine
# with `./deploy.sh install`, which also deploys the server afterwards.
#
#   scripts/install.sh                      install whatever is missing
#   scripts/install.sh --check              only report what is missing; change nothing
#   scripts/install.sh --only torch accel   run just these steps
#   scripts/install.sh --with-models        also download the model files
#   scripts/install.sh -- --skip ref2va --workers 4 --connections 8
#                                           arguments after -- go to prepare_models.py
#
# Every step first checks whether its work is already done and skips it then, so the script can be
# rerun after an interruption (downloads resume, half-made clones and environments are redone).
# Steps, in order: system driver python comfyui torch requirements accel kitchen nodes models.
#
# Settings are the H3_* variables of .env (see .env.example); the environment wins over .env.
# Exit status: 0 done (or nothing missing with --check), 1 failed or something missing, 3 reboot needed.
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(dirname "$HERE")

if [ "${H3_MANAGED_SETUP:-0}" != 1 ] && [ -f "$ROOT/.env" ]; then
  # Keep values that were set explicitly for this run.
  preset=$(env | grep -E '^(H3_|HF_|PIP_)' || true)
  set -a; . "$ROOT/.env"; set +a
  while IFS= read -r line; do [ -n "$line" ] && export "$line"; done <<< "$preset"
fi

STEPS="system driver python comfyui torch requirements accel kitchen nodes models"
CHECK=0 REPORT=0 WITH_MODELS=0 ONLY="" SKIP="" MODEL_ARGS=()
usage() { sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; }
mode=""
while [ $# -gt 0 ]; do
  case "$1" in
    --check) CHECK=1 mode="" ;;
    --report) CHECK=1 REPORT=1 mode="" ;;
    --with-models) WITH_MODELS=1 mode="" ;;
    --only) mode=only ;;
    --skip) mode=skip ;;
    -h|--help) usage; exit 0 ;;
    --) shift; WITH_MODELS=1; MODEL_ARGS=("$@"); break ;;
    -*) echo "unknown option $1" >&2; usage >&2; exit 2 ;;
    *)
      case " $STEPS " in *" $1 "*) ;; *) echo "unknown step $1 (steps: $STEPS)" >&2; exit 2 ;; esac
      case "$mode" in
        only) ONLY="$ONLY $1" ;;
        skip) SKIP="$SKIP $1" ;;
        *) echo "unexpected argument $1" >&2; usage >&2; exit 2 ;;
      esac ;;
  esac
  shift
done

# --- settings ----------------------------------------------------------------

# Oldest ComfyUI commit the server works with (v0.44.0 + 14 commits, the first with RelayVSR); a new
# checkout is made at H3_COMFYUI_REF, by default this tested commit.
COMFYUI_MIN=2f894332
COMFYUI_REF=${H3_COMFYUI_REF:-$COMFYUI_MIN}
# Mirror of github.com for clones and the conda installer, for networks that cannot reach it.
GITHUB=${H3_GITHUB:-https://github.com}
COMFYUI_REPO=${H3_COMFYUI_REPO:-$GITHUB/comfyanonymous/ComfyUI}
LARRYVRH_NODE=ComfyUI-MiniMax-H3-Turbo
# The reference machine's versions. The cu128 build runs on NVIDIA driver 570 and newer, and the pinned
# audio.cpp runtime uses the CUDA 12 libraries this build brings into the environment.
TORCH_INDEX=${H3_TORCH_INDEX:-https://download.pytorch.org/whl/cu128}
TORCH_SPEC=${H3_TORCH_SPEC:-torch==2.11.0 torchvision==0.26.0 torchaudio==2.11.0}
MIN_DRIVER=570
PYTHON_VERSION=${H3_PYTHON_VERSION:-3.12}
CONDA_ENV=${H3_CONDA_ENV:-comfyui}
CONDA_SH=${H3_CONDA_SH:-$HOME/miniconda3/etc/profile.d/conda.sh}
CONDA_ROOT=${CONDA_SH%/etc/profile.d/conda.sh}
CONDA_INSTALLER=${H3_CONDA_INSTALLER:-$GITHUB/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh}
# conda-forge, or a mirror of it such as https://mirrors.ustc.edu.cn/anaconda/cloud/conda-forge.
CONDA_CHANNEL=${H3_CONDA_CHANNEL:-conda-forge}
# NVIDIA's CUDA apt repository; https://developer.download.nvidia.cn/compute/cuda/repos serves the same.
CUDA_REPO=${H3_CUDA_REPO:-https://developer.download.nvidia.com/compute/cuda/repos}
BUILD=${H3_BUILD_DIR:-$HOME/build}
# Unset means the default flags; set-but-empty means none.
COMFY_ARGS=${H3_COMFY_ARGS-"--enable-triton-backend --use-sage-attention"}
COMFYUI=${H3_COMFYUI:-}
case "$COMFYUI" in "~"*) COMFYUI=$HOME${COMFYUI#"~"} ;; esac

SUDO=""
[ "$(id -u)" = 0 ] || SUDO=sudo
WHY=""     # why the last check failed
PY=""      # the environment's python, once it exists
MISSING="" # steps --check found undone

log() { printf '%s\n' "$*"; }
die() { printf '!! %s\n' "$*" >&2; exit 1; }
have() { command -v "$1" > /dev/null 2>&1; }
selected() {
  case " $SKIP " in *" $1 "*) return 1 ;; esac
  if [ -z "$ONLY" ]; then
    [ "$1" != models ] || [ "$WITH_MODELS" = 1 ]
    return
  fi
  case " $ONLY " in *" $1 "*) return 0 ;; esac
  return 1
}
apt_install() {
  [ "${H3_MANAGED_SETUP:-0}" != 1 ] || die "Install the missing system packages on the host: $*"
  have apt-get || die "no apt-get on this system; install these yourself and rerun: $*"
  log "    apt-get install $*"
  # One broken third-party repository makes `apt-get update` fail while the others refresh fine.
  $SUDO apt-get update -qq || log "    apt-get update reported errors; installing from the package lists that did refresh"
  $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$@"
}
# Clone into a temporary directory and move it into place, so an interrupted clone is never mistaken
# for a finished one. Usage: clone <url> <dir> [git clone options...]
clone() {
  local url=$1 dir=$2
  shift 2
  rm -rf "$dir.partial"
  mkdir -p "$(dirname "$dir")"
  git clone "$@" "$url" "$dir.partial"
  [ ! -d "$dir" ] || rmdir "$dir" 2> /dev/null || die "$dir exists and is not empty; move it away and rerun"
  mv "$dir.partial" "$dir"
}
pip() { "$PY" -m pip --disable-pip-version-check "$@"; }

# Sets PY to the environment's python; fails while the environment does not exist.
find_python() {
  PY=""
  if [ -n "${H3_PYTHON:-}" ]; then
    [ -x "$H3_PYTHON" ] && PY=$H3_PYTHON
  elif [ -x "$CONDA_ROOT/bin/conda" ]; then
    local prefix
    prefix=$("$CONDA_ROOT/bin/conda" env list 2> /dev/null | awk -v n="$CONDA_ENV" '$1 == n { print $NF }' | head -n 1)
    [ -n "$prefix" ] && [ -x "$prefix/bin/python" ] && PY=$prefix/bin/python
  fi
  [ -n "$PY" ]
}
need_python() { find_python || { WHY="the Python environment does not exist yet"; return 1; }; }
need_comfyui() { [ -f "$COMFYUI/main.py" ] || { WHY="ComfyUI is not installed yet"; return 1; }; }

# --- system packages ---------------------------------------------------------

# Command -> apt package. gcc is needed at run time too: triton compiles its kernels with it.
SYSTEM_TOOLS="git:git curl:curl rsync:rsync python3:python3 gcc:build-essential g++:build-essential make:build-essential ffmpeg:ffmpeg aria2c:aria2 bzip2:bzip2"

missing_packages() {
  local pair out=""
  for pair in $SYSTEM_TOOLS; do
    have "${pair%%:*}" || case " $out " in *" ${pair#*:} "*) ;; *) out="$out ${pair#*:}" ;; esac
  done
  printf '%s' "${out# }"
}
check_system() {
  [ "$(uname -s)" = Linux ] && [ "$(uname -m)" = x86_64 ] || { WHY="needs Linux on x86_64, this is $(uname -s) $(uname -m)"; return 1; }
  local missing
  missing=$(missing_packages)
  [ -z "$missing" ] || { WHY="missing packages: $missing"; return 1; }
}
install_system() {
  [ "$(uname -s)" = Linux ] && [ "$(uname -m)" = x86_64 ] || die "$WHY"
  # shellcheck disable=SC2046
  apt_install ca-certificates $(missing_packages)
}

# --- NVIDIA driver -----------------------------------------------------------

driver_version() { nvidia-smi --query-gpu=driver_version --format=csv,noheader 2> /dev/null | head -n 1; }
check_driver() {
  local version
  version=$(driver_version)
  [ -n "$version" ] || { WHY="no working NVIDIA driver (nvidia-smi does not answer)"; return 1; }
  [ "${version%%.*}" -ge "$MIN_DRIVER" ] || { WHY="driver $version is older than $MIN_DRIVER, which torch cu128 needs"; return 1; }
}
install_driver() {
  local version
  version=$(driver_version)
  if [ -n "$version" ]; then
    die "NVIDIA driver $version is installed but older than $MIN_DRIVER. Replacing a driver is left to you:" \
      "upgrade it (e.g. sudo apt-get install nvidia-driver-$MIN_DRIVER), reboot and rerun."
  fi
  if ! have nvidia-smi; then
    if [ -n "${H3_NVIDIA_DRIVER:-}" ]; then
      apt_install "$H3_NVIDIA_DRIVER"
    else
      apt_install ubuntu-drivers-common
      log "    installing the driver Ubuntu recommends for this GPU"
      $SUDO ubuntu-drivers install
    fi
  fi
  # A freshly installed kernel module usually loads without a reboot unless nouveau holds the GPU.
  $SUDO modprobe nvidia 2> /dev/null || true
  if [ -z "$(driver_version)" ]; then
    log "!! the NVIDIA driver is installed but not loaded yet: reboot (sudo reboot), then rerun this script."
    exit 3
  fi
}

# --- Python environment ------------------------------------------------------

check_python() {
  find_python || {
    if [ -n "${H3_PYTHON:-}" ]; then WHY="no interpreter at H3_PYTHON=$H3_PYTHON"
    elif [ ! -f "$CONDA_SH" ]; then WHY="no conda at $CONDA_ROOT"
    else WHY="no conda env named $CONDA_ENV"; fi
    return 1
  }
  "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2> /dev/null || { WHY="$PY is older than Python 3.10 or broken"; return 1; }
  "$PY" -m pip --version > /dev/null 2>&1 || { WHY="$PY has no pip"; return 1; }
}
install_python() {
  if [ -n "${H3_PYTHON:-}" ]; then
    # H3_PYTHON is <venv>/bin/python: make that venv from the system python.
    local venv
    venv=$(dirname "$(dirname "$H3_PYTHON")")
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || die "the system python3 is older than 3.10; leave H3_PYTHON empty to use conda"
    python3 -c 'import ensurepip, venv' 2> /dev/null || apt_install python3-venv
    log "    creating the venv $venv"
    if [ "${H3_MANAGED_SETUP:-0}" = 1 ]; then
      if [ -d "$venv" ] && [ ! -f "$venv/pyvenv.cfg" ] && [ -n "$(ls -A "$venv")" ]; then
        die "Choose an empty directory or an existing venv; $venv is not a Python environment."
      fi
      python3 -m venv "$venv"
    else
      python3 -m venv --clear "$venv"
    fi
    return
  fi
  if [ ! -x "$CONDA_ROOT/bin/conda" ]; then
    local installer=$BUILD/miniforge.sh
    mkdir -p "$BUILD"
    log "    downloading Miniforge (conda-forge's installer) to $CONDA_ROOT"
    curl -fL --retry 3 -C - -o "$installer.part" "$CONDA_INSTALLER" && mv "$installer.part" "$installer"
    # -u: finish over what an interrupted run left behind.
    bash "$installer" -b -u -p "$CONDA_ROOT"
    rm -f "$installer"
  fi
  log "    creating the conda env $CONDA_ENV (python $PYTHON_VERSION)"
  # conda-forge only: Anaconda's default channels refuse to work unattended until their terms are accepted.
  "$CONDA_ROOT/bin/conda" create -y -q -n "$CONDA_ENV" --override-channels -c "$CONDA_CHANNEL" "python=$PYTHON_VERSION" pip
}

# --- ComfyUI -----------------------------------------------------------------

check_comfyui() {
  [ -n "$COMFYUI" ] || { WHY="H3_COMFYUI is not set"; return 1; }
  [ -f "$COMFYUI/main.py" ] && git -C "$COMFYUI" rev-parse HEAD > /dev/null 2>&1 || { WHY="no ComfyUI checkout at $COMFYUI"; return 1; }
  git -C "$COMFYUI" merge-base --is-ancestor "$COMFYUI_MIN" HEAD 2> /dev/null || {
    WHY="the checkout at $COMFYUI ($(git -C "$COMFYUI" rev-parse --short HEAD)) is older than $COMFYUI_MIN"
    return 1
  }
}
install_comfyui() {
  [ -n "$COMFYUI" ] || die "H3_COMFYUI is not set; put the path ComfyUI should live at in .env"
  if git -C "$COMFYUI" rev-parse HEAD > /dev/null 2>&1; then
    die "$WHY. An existing checkout is not updated for you: run 'git -C $COMFYUI pull' (or checkout $COMFYUI_MIN" \
      "or newer) and rerun; the requirements step then installs what the new version pins."
  fi
  log "    cloning $COMFYUI_REPO at $COMFYUI_REF into $COMFYUI"
  rm -rf "$COMFYUI.partial"
  mkdir -p "$(dirname "$COMFYUI")"
  # Without file history (fetched on demand), which is most of the repository's size.
  git clone --filter=blob:none "$COMFYUI_REPO" "$COMFYUI.partial"
  git -C "$COMFYUI.partial" checkout -q "$COMFYUI_REF"
  [ ! -d "$COMFYUI" ] || rmdir "$COMFYUI" 2> /dev/null || die "$COMFYUI exists, is not a ComfyUI checkout and is not empty"
  mv "$COMFYUI.partial" "$COMFYUI"
}

# --- PyTorch -----------------------------------------------------------------

check_torch() {
  need_python || return 1
  local out
  out=$("$PY" -W ignore -c '
import torch, torchvision, torchaudio
assert torch.version.cuda, "this torch build has no CUDA support"
assert torch.cuda.is_available(), "torch cannot use the GPU (driver too old for this build?)"
' 2>&1) || { WHY=$(printf '%s' "$out" | tail -n 1); return 1; }
}
install_torch() {
  log "    installing $TORCH_SPEC from $TORCH_INDEX"
  # shellcheck disable=SC2086
  pip install $TORCH_SPEC --index-url "$TORCH_INDEX"
}

# --- ComfyUI's requirements --------------------------------------------------

# Every requirement installed, pinned ones at their pinned version. The frontend, template and docs
# packages are not checked: the server never starts ComfyUI's web UI.
check_requirements() {
  need_python || return 1
  need_comfyui || return 1
  local out
  out=$("$PY" - "$COMFYUI/requirements.txt" << 'EOF' 2>&1
import re, sys
from importlib import metadata

unused = ("comfyui-frontend-package", "comfyui-workflow-templates", "comfyui-embedded-docs")
wrong = []
for line in [*open(sys.argv[1]), "aiohttp", "Pillow"]:
    line = line.split("#")[0].split(";")[0].strip()
    m = re.match(r"([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*(?:==\s*([^\s,]+))?", line)
    if not m or m.group(1).lower().replace("_", "-") in unused:
        continue
    name, pin = m.groups()
    try:
        found = metadata.version(name)
    except metadata.PackageNotFoundError:
        wrong.append(name)
        continue
    if pin and found != pin:
        wrong.append(f"{name} {found} (pinned {pin})")
if wrong:
    sys.exit(", ".join(wrong))
EOF
  ) || { WHY="not installed as ComfyUI's requirements.txt asks: $out"; return 1; }
  [ -x "${PY%/*}/uv" ] || have uv || [ -x "$HOME/.local/bin/uv" ] || {
    WHY="uv is missing (used by the optional audio tools)"
    return 1
  }
}
install_requirements() {
  pip install -r "$COMFYUI/requirements.txt" uv 'aiohttp>=3.10,<4' 'Pillow>=10,<13'
}

# --- triton and SageAttention ------------------------------------------------

accel_packages() {
  case "$COMFY_ARGS" in *--enable-triton-backend*) printf 'triton ' ;; esac
  case "$COMFY_ARGS" in *--use-sage-attention*) printf 'triton sageattention ' ;; esac
}
check_accel() {
  local module missing=""
  for module in $(accel_packages); do
    need_python || return 1
    "$PY" -c "from importlib import metadata; metadata.version('$module')" 2> /dev/null || missing="$missing $module"
  done
  [ -z "$missing" ] || { WHY="H3_COMFY_ARGS asks for them, not installed:$missing"; return 1; }
}
install_accel() {
  # shellcheck disable=SC2046
  pip install $(accel_packages | tr ' ' '\n' | sort -u)
}

# --- comfy_kitchen's CUDA backend --------------------------------------------

# comfy_kitchen runs the int8 checkpoints' matmuls and the sparse attention. Its published wheels are
# built for CUDA 13, and stock ComfyUI switches the backend off below cu130; on a cu12x torch it is
# rebuilt from source against the matching CUDA toolkit and ComfyUI gets a one-line patch (see the
# README section "comfy_kitchen on PyTorch older than cu130"). Without it everything still runs on
# triton, only 17-48% slower: `--skip kitchen` is safe.
KITCHEN_PATCHED='if cuda_version < (13,) and not ck.list_backends().get("cuda", {}).get("available"):'
KITCHEN_STOCK='if cuda_version < (13,):'

kitchen_backend() { "$PY" -W ignore -c 'import comfy_kitchen as ck; print(ck.list_backends()["cuda"]["available"])' 2> /dev/null; }
torch_cuda() { "$PY" -W ignore -c 'import torch; print(torch.version.cuda or "")' 2> /dev/null; }
check_kitchen() {
  need_python || return 1
  need_comfyui || return 1
  local cuda
  cuda=$(torch_cuda)
  [ -n "$cuda" ] || { WHY="PyTorch is not installed yet"; return 1; }
  [ "$(kitchen_backend)" = True ] || { WHY="comfy_kitchen's CUDA backend does not load with the published wheel on CUDA $cuda"; return 1; }
  if [ "${cuda%%.*}" -lt 13 ] && grep -qF "$KITCHEN_STOCK" "$COMFYUI/comfy/quant_ops.py"; then
    WHY="ComfyUI's comfy/quant_ops.py still disables the CUDA backend below cu130"
    return 1
  fi
}
install_cuda_toolkit() {
  [ "${H3_MANAGED_SETUP:-0}" != 1 ] || die "Install the matching CUDA toolkit on the host before building comfy_kitchen."
  local cuda=$1 id="" version=""
  # shellcheck disable=SC1091
  . /etc/os-release
  id=${ID:-} version=${VERSION_ID:-}
  [ "$id" = ubuntu ] || die "the CUDA $cuda toolkit is installed automatically on Ubuntu only; install it to /usr/local/cuda-$cuda" \
    "yourself and rerun, or rerun with --skip kitchen"
  local keyring=$BUILD/cuda-keyring.deb
  mkdir -p "$BUILD"
  log "    adding NVIDIA's apt repository and installing cuda-toolkit-${cuda/./-} (several GB)"
  curl -fL --retry 3 -o "$keyring" "$CUDA_REPO/ubuntu${version/./}/x86_64/cuda-keyring_1.1-1_all.deb"
  $SUDO dpkg -i "$keyring"
  rm -f "$keyring"
  # The keyring package points apt at NVIDIA's .com host; use the configured one instead.
  local list
  for list in /etc/apt/sources.list.d/cuda-*.list; do
    [ -f "$list" ] && $SUDO sed -i "s#https://developer.download.nvidia.com/compute/cuda/repos#$CUDA_REPO#" "$list"
  done
  apt_install "cuda-toolkit-${cuda/./-}"
}
build_kitchen() {
  local cuda=$1 version archs src wheel
  [ -x "/usr/local/cuda-$cuda/bin/nvcc" ] || install_cuda_toolkit "$cuda"
  [ -x "/usr/local/cuda-$cuda/bin/nvcc" ] || die "no nvcc at /usr/local/cuda-$cuda/bin after installing the toolkit"
  version=$("$PY" -c 'from importlib import metadata; print(metadata.version("comfy-kitchen"))')
  # Compute capabilities of the GPUs, without the dot: 8.9 -> 89.
  archs=$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader | tr -d '. ' | sort -u | paste -sd ';' -)
  src=$BUILD/comfy-kitchen-$version
  wheel=$(ls "$BUILD/dist/comfy_kitchen-$version-"*.whl 2> /dev/null | head -n 1 || true)
  if [ -z "$wheel" ]; then
    [ -d "$src/.git" ] || clone "$GITHUB/Comfy-Org/comfy-kitchen" "$src" --branch "v$version" --depth 1 --recurse-submodules --shallow-submodules
    log "    building comfy_kitchen $version for CUDA $cuda, architecture $archs (a few minutes; log in $BUILD/kitchen-build.log)"
    rm -rf "$BUILD/dist.partial"
    (
      cd "$src"
      export CUDA_HOME=/usr/local/cuda-$cuda PATH=/usr/local/cuda-$cuda/bin:$PATH COMFY_CUDA_ARCHS=$archs
      MAX_JOBS=$(nproc) CMAKE_BUILD_PARALLEL_LEVEL=$(nproc) "$PY" -m pip wheel . --no-deps -w "$BUILD/dist.partial" -v \
        > "$BUILD/kitchen-build.log" 2>&1
    ) || die "the comfy_kitchen build failed; see $BUILD/kitchen-build.log (or rerun with --skip kitchen)"
    mkdir -p "$BUILD/dist"
    mv "$BUILD/dist.partial"/comfy_kitchen-*.whl "$BUILD/dist/"
    rm -rf "$BUILD/dist.partial"
    wheel=$(ls "$BUILD/dist/comfy_kitchen-$version-"*.whl | head -n 1)
  fi
  log "    installing $wheel"
  pip install --force-reinstall --no-deps "$wheel"
  [ "$(kitchen_backend)" = True ] || die "the rebuilt comfy_kitchen's CUDA backend still does not load: $("$PY" -W ignore -c \
    'import comfy_kitchen as ck; print(ck.list_backends()["cuda"].get("unavailable_reason"))' 2>&1 | tail -n 1)"
}
install_kitchen() {
  local cuda
  cuda=$(torch_cuda)
  if [ "$(kitchen_backend)" != True ]; then
    [ "${cuda%%.*}" -lt 13 ] || die "comfy_kitchen's CUDA backend does not load although torch is built for CUDA $cuda;" \
      "this usually means the NVIDIA driver is older than the published wheel needs (r580)"
    build_kitchen "$cuda"
  fi
  local file=$COMFYUI/comfy/quant_ops.py
  if [ "${cuda%%.*}" -lt 13 ] && grep -qF "$KITCHEN_STOCK" "$file"; then
    log "    patching comfy/quant_ops.py (original kept as quant_ops.py.orig)"
    [ -f "$file.orig" ] || cp "$file" "$file.orig"
    "$PY" - "$file" "$KITCHEN_STOCK" "$KITCHEN_PATCHED" << 'EOF'
import sys
from pathlib import Path

path, old, new = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
path.write_text(path.read_text().replace(old, new))
EOF
  fi
}

# --- custom nodes ------------------------------------------------------------

check_nodes() {
  need_comfyui || return 1
  [ -d "$COMFYUI/custom_nodes/$LARRYVRH_NODE/.git" ] || { WHY="the larryvrh LoRA's node $LARRYVRH_NODE is not in custom_nodes"; return 1; }
}
install_nodes() {
  local dir=$COMFYUI/custom_nodes/$LARRYVRH_NODE
  clone "$GITHUB/larryvrh/$LARRYVRH_NODE" "$dir"
  [ ! -f "$dir/requirements.txt" ] || pip install -r "$dir/requirements.txt"
}

# --- models ------------------------------------------------------------------

# Files of the selected groups that are not on disk yet (existence only; the download verifies them).
missing_models() {
  local audio=${H3_AUDIOCPP_DIR:-$(dirname "$COMFYUI")/audio_cpp} path
  python3 "$HERE/prepare_models.py" --list ${MODEL_ARGS[@]+"${MODEL_ARGS[@]}"} | awk '{ print $2 }' | while IFS= read -r path; do
    case "$path" in
      audio_cpp/*) path=$audio/${path#audio_cpp/} ;;
      *) path=$COMFYUI/$path ;;
    esac
    [ -e "$path" ] || printf '%s\n' "$path"
  done
}
check_models() {
  need_comfyui || return 1
  local missing
  missing=$(missing_models) || { WHY="could not list the models"; return 1; }
  [ -z "$missing" ] || { WHY="$(printf '%s\n' "$missing" | wc -l | tr -d ' ') model files to download, e.g. $(printf '%s\n' "$missing" | head -n 1)"; return 1; }
  # The runtime archive can be present without having been unpacked.
  local audio=${H3_AUDIOCPP_DIR:-$(dirname "$COMFYUI")/audio_cpp}
  [ ! -d "$audio/packages" ] || [ -f "$audio/runtime/.studio-runtime.json" ] || { WHY="the audio.cpp runtime is downloaded but not installed"; return 1; }
}
install_models() {
  log "    free space at $COMFYUI: $(df -h --output=avail "$COMFYUI" | tail -n 1 | tr -d ' ')"
  H3_COMFYUI=$COMFYUI python3 "$HERE/prepare_models.py" --comfyui "$COMFYUI" ${MODEL_ARGS[@]+"${MODEL_ARGS[@]}"}
}

# --- run ---------------------------------------------------------------------

TITLE_system="system packages"
TITLE_driver="NVIDIA driver"
TITLE_python="Python environment"
TITLE_comfyui="ComfyUI checkout"
TITLE_torch="PyTorch with CUDA"
TITLE_requirements="ComfyUI's Python requirements"
TITLE_accel="triton and SageAttention"
TITLE_kitchen="comfy_kitchen CUDA backend"
TITLE_nodes="custom nodes"
TITLE_models="models"

for name in $STEPS; do
  title=TITLE_$name
  if ! selected "$name"; then
    if [ "$REPORT" = 0 ]; then log "--  ${!title}: skipped"; fi
    continue
  fi
  WHY=""
  if "check_$name"; then
    if [ "$REPORT" = 1 ]; then printf '%s\tready\n' "$name"; else log "ok  ${!title}"; fi
    continue
  fi
  if [ "$CHECK" = 1 ]; then
    if [ "$REPORT" = 1 ]; then printf '%s\tmissing\t%s\n' "$name" "${WHY//$'\n'/ }"; else log "!!  ${!title}: $WHY"; fi
    MISSING="$MISSING $name"
    continue
  fi
  log "==> ${!title}: $WHY"
  "install_$name"
  WHY=""
  "check_$name" || die "${!title} still not right after installing: $WHY"
  log "ok  ${!title}"
done

if [ "$CHECK" = 1 ]; then
  [ -z "$MISSING" ] || { log; log "missing:$MISSING. Run without --check to install."; exit 1; }
  log; log "nothing is missing."
  exit 0
fi
log
log "The machine is ready. Deploy the server from your own machine with ./deploy.sh"
log "(not installed here: Strata for LLM batches, which is optional and lives outside this repo)."
