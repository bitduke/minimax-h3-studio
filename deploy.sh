#!/usr/bin/env bash
# Deploy the MiniMax-H3 Studio server and/or web UI to a GPU machine over SSH.
#
#   ./deploy.sh          frontend + server (restarts the service)
#   ./deploy.sh web      frontend only (no restart; loaded weights stay warm)
#   ./deploy.sh server   server only (restarts the service)
#   ./deploy.sh models   download the checkpoints into $H3_COMFYUI/models on the GPU machine
#                        (extra arguments go to scripts/prepare_models.py, e.g. --skip ref2va)
#   ./deploy.sh audio-tools  install standalone song cover and AuK runtimes without restarting
#   ./deploy.sh install  set up a bare GPU machine with scripts/install.sh (NVIDIA driver, conda env,
#                        ComfyUI and PyTorch; weights are optional), then deploy frontend + server.
#                        Extra arguments go to install.sh: --check only reports what is missing.
#
# Settings come from .env (see .env.example); variables already set in the
# environment win over .env. A restart is refused while a job is running or
# queued; FORCE=1 overrides.
set -euo pipefail
cd "$(dirname "$0")"

TARGET=${1:-all}
case "$TARGET" in all|web|server|models|audio-tools|install) ;; *) echo "usage: $0 [all|web|server|models|audio-tools|install]" >&2; exit 2 ;; esac
[ $# -gt 0 ] && shift

if [ -f .env ]; then
  # Keep values that were set explicitly for this run.
  preset=$(env | grep -E '^(H3_|HF_|PIP_)' || true)
  set -a; . ./.env; set +a
  while IFS= read -r line; do [ -n "$line" ] && export "$line"; done <<< "$preset"
fi

need() { [ -n "${!1:-}" ] || { echo "!! $1 is not set; copy .env.example to .env and fill it in" >&2; exit 2; }; }
need H3_DEPLOY_HOST

HOST=$H3_DEPLOY_HOST
PORT=${H3_PORT:-8190}
SERVICE=${H3_SERVICE:-h3-server}

remote() { ssh -o BatchMode=yes "$HOST" "$@"; }
health() { remote "curl -fsS --max-time 5 http://127.0.0.1:$PORT/api/health" 2>/dev/null || true; }

# Remote defaults depend on the SSH user's home directory.
REMOTE_HOME=$(remote 'printf %s "$HOME"')
expand_remote_tilde() {
  case "$1" in
    "~") printf '%s' "$REMOTE_HOME" ;;
    "~/"*) printf '%s/%s' "$REMOTE_HOME" "${1#"~/"}" ;;
    *) printf '%s' "$1" ;;
  esac
}
REMOTE=$(expand_remote_tilde "${H3_DEPLOY_DIR:-$REMOTE_HOME/minimax-h3-studio}")
# Jobs database and generated files; may live on another disk than the code.
DATA=$(expand_remote_tilde "${H3_DATA_DIR:-$REMOTE/data}")
[ -z "${H3_COMFYUI:-}" ] || H3_COMFYUI=$(expand_remote_tilde "$H3_COMFYUI")

deploy_web() {
  echo "==> building web"
  (cd web && { [ -d node_modules ] || npm install --no-audit --no-fund; } && npm run build)
  echo "==> uploading web/dist"
  remote "rm -rf '$REMOTE/web_dist.new' && mkdir -p '$REMOTE'"
  scp -q -r web/dist "$HOST:$REMOTE/web_dist.new"
  # Swap in one step so the running server never serves a half-copied build.
  remote "cd '$REMOTE' && rm -rf web_dist.old && { [ ! -d web_dist ] || mv web_dist web_dist.old; } && mv web_dist.new web_dist && rm -rf web_dist.old"
}

render_unit() {
  local user=${H3_SERVICE_USER:-$(remote whoami)} service_home=$REMOTE_HOME activate python unit
  if [ -n "${H3_SERVICE_USER:-}" ]; then
    service_home=$(remote "getent passwd '$user' | cut -d: -f6")
    [ -n "$service_home" ] || service_home=$REMOTE_HOME
  fi
  # Unset means the default flags; set-but-empty means none.
  local comfy_args=${H3_COMFY_ARGS-"--enable-triton-backend --use-sage-attention"}
  if [ -n "${H3_PYTHON:-}" ]; then
    activate="" python=$(printf %q "$H3_PYTHON")
  elif [ -n "${H3_COMFYUI:-}" ]; then
    activate="source $(printf %q "${H3_CONDA_SH:-$service_home/miniconda3/etc/profile.d/conda.sh}") && conda activate $(printf %q "${H3_CONDA_ENV:-comfyui}") && "
    python=python
  else
    activate="" python=$(printf %q "$REMOTE/.studio/bootstrap/bin/python")
  fi
  unit=$(<server/h3-server.service.in)
  unit=${unit//@USER@/$user}
  unit=${unit//@DIR@/$REMOTE}
  unit=${unit//@DATA@/$DATA}
  unit=${unit//@COMFYUI@/${H3_COMFYUI:-}}
  unit=${unit//@CONFIGURED_PYTHON@/${H3_PYTHON:-}}
  unit=${unit//@AUDIOCPP_DIR@/${H3_AUDIOCPP_DIR:-}}
  unit=${unit//@AUDIOCPP_PORT@/${H3_AUDIOCPP_PORT:-8191}}
  unit=${unit//@AUDIOCPP_THREADS@/${H3_AUDIOCPP_THREADS:-8}}
  unit=${unit//@AUDIOCPP_INSTANCES@/${H3_AUDIOCPP_INSTANCES:-1}}
  unit=${unit//@AUDIOCPP_TIMEOUT@/${H3_AUDIOCPP_TIMEOUT:-1800}}
  unit=${unit//@AUDIO_TOOLS_DIR@/${H3_AUDIO_TOOLS_DIR:-}}
  unit=${unit//@STRATA_DIR@/${H3_STRATA_DIR:-}}
  unit=${unit//@STRATA_CONFIG@/${H3_STRATA_CONFIG:-}}
  unit=${unit//@STRATA_PORT@/${H3_STRATA_PORT:-8192}}
  unit=${unit//@STRATA_PARALLEL@/${H3_STRATA_PARALLEL:-8}}
  unit=${unit//@STRATA_CONCURRENCY@/${H3_STRATA_CONCURRENCY:-16}}
  unit=${unit//@STRATA_TIMEOUT@/${H3_STRATA_TIMEOUT:-1800}}
  unit=${unit//@HOST@/${H3_HOST:-0.0.0.0}}
  unit=${unit//@PORT@/$PORT}
  unit=${unit//@HTTPS@/${H3_HTTPS:-}}
  unit=${unit//@HTTPS_PORT@/${H3_HTTPS_PORT:-8443}}
  unit=${unit//@TLS_HOSTS@/${H3_TLS_HOSTS:-}}
  unit=${unit//@COMFY_ARGS@/$comfy_args}
  unit=${unit//@ACTIVATE@/$activate}
  unit=${unit//@PYTHON@/$python}
  printf '%s\n' "$unit"
}

render_download_environment() {
  local key value
  for key in HF_TOKEN PIP_INDEX_URL; do
    value=${!key:-}
    [ -n "$value" ] || continue
    value=${value//\\/\\\\}
    value=${value//\"/\\\"}
    printf '%s="%s"\n' "$key" "$value"
  done
}

deploy_server() {
  local status
  status=$(health)
  if [ -n "$status" ] && [ "${FORCE:-0}" != 1 ] && echo "$status" | grep -qE '"running": "[0-9a-f]+"|"queued": [1-9]|"dictating": true|"environment_busy": true|"model_download_active": true'; then
    echo "!! jobs are running or queued: $status" >&2
    echo "!! a restart would drop them; rerun with FORCE=1 to restart anyway" >&2
    exit 1
  fi
  echo "==> syncing server code to $HOST:$REMOTE"
  remote "mkdir -p '$REMOTE/server' '$REMOTE/comfy_launcher' '$DATA'"
  rsync -az --delete --exclude __pycache__ --exclude .DS_Store server/ "$HOST:$REMOTE/server/"
  rsync -az comfy_launcher/run_h3.py "$HOST:$REMOTE/comfy_launcher/"
  rsync -az --delete --exclude __pycache__ --exclude .DS_Store scripts/ "$HOST:$REMOTE/scripts/"
  render_download_environment | remote "umask 077 && cd '$REMOTE' &&
    tmp=\$(mktemp .model-download.env.XXXXXXXX) &&
    cat > \"\$tmp\" && mv -f \"\$tmp\" .model-download.env"
  if [ -z "${H3_COMFYUI:-}" ] && [ -z "${H3_PYTHON:-}" ]; then
    echo "==> preparing the lightweight Setup environment"
    remote "bash '$REMOTE/scripts/bootstrap.sh' --prepare-only"
  fi
  echo "==> installing systemd unit $SERVICE and restarting"
  render_unit | remote "sudo tee /etc/systemd/system/$SERVICE.service > /dev/null \
    && sudo systemctl daemon-reload && sudo systemctl enable --quiet $SERVICE && sudo systemctl restart $SERVICE"
  echo "==> waiting for the server"
  for _ in $(seq 1 90); do
    status=$(health)
    if echo "$status" | grep -q '"state": "ready"'; then echo "    ready: $status"; return; fi
    if echo "$status" | grep -q '"setup_required": true'; then echo "    Studio Environment is ready for setup at /environment"; return; fi
    if echo "$status" | grep -q '"state": "error"'; then echo "!! engine failed to load: $status" >&2; exit 1; fi
    sleep 2
  done
  echo "!! server did not become ready; see: ssh $HOST journalctl -u $SERVICE -n 100" >&2
  exit 1
}

# The model list and the scripts that read it. A bare machine may not have rsync yet, so this uses scp.
sync_scripts() {
  remote "mkdir -p '$REMOTE/server' '$REMOTE/comfy_launcher' '$REMOTE/scripts'"
  scp -q server/model_catalog.py server/image_models.py server/audio_catalog.py "$HOST:$REMOTE/server/"
  scp -q scripts/install.sh scripts/prepare_models.py scripts/model_download.py scripts/prepare_audio_runtime.py "$HOST:$REMOTE/scripts/"
}

# Settings install.sh and prepare_models.py read, as VAR=value words for the remote command line.
remote_env() {
  local name out=""
  for name in H3_COMFYUI H3_CONDA_ENV H3_CONDA_SH H3_PYTHON H3_PYTHON_VERSION H3_COMFY_ARGS H3_AUDIOCPP_DIR \
    H3_COMFYUI_REF H3_COMFYUI_REPO H3_GITHUB H3_CONDA_INSTALLER H3_TORCH_INDEX H3_TORCH_SPEC H3_NVIDIA_DRIVER \
    H3_BUILD_DIR H3_CONDA_CHANNEL H3_CUDA_REPO H3_MODEL_SOURCE HF_ENDPOINT HF_TOKEN PIP_INDEX_URL; do
    # H3_COMFY_ARGS set but empty means no flags; every other empty value means the default.
    if [ -n "${!name:-}" ] || { [ "$name" = H3_COMFY_ARGS ] && [ -n "${H3_COMFY_ARGS+set}" ]; }; then
      out+="$name=$(printf %q "${!name}") "
    fi
  done
  printf %s "$out"
}

install_machine() {
  need H3_COMFYUI
  echo "==> syncing the install scripts to $HOST:$REMOTE"
  sync_scripts
  local args=""
  [ $# -eq 0 ] || args=$(printf ' %q' "$@")
  # -t: sudo may ask for a password while system packages and the driver are installed.
  ssh -t "$HOST" "$(remote_env)bash '$REMOTE/scripts/install.sh'$args"
}

deploy_models() {
  need H3_COMFYUI
  echo "==> syncing the model list to $HOST:$REMOTE"
  sync_scripts
  echo "==> downloading into $H3_COMFYUI/models (rerun to resume if interrupted)"
  local args=""
  [ $# -eq 0 ] || args=$(printf ' %q' "$@")
  ssh -t "$HOST" "$(remote_env)python3 '$REMOTE/scripts/prepare_models.py' --comfyui '$H3_COMFYUI'$args"
}

deploy_audio_tools() {
  local folder args=""
  folder=$(expand_remote_tilde "${H3_AUDIO_TOOLS_DIR:-$DATA/audio_tools}")
  remote "mkdir -p '$REMOTE/server' '$REMOTE/scripts'"
  scp -q server/audio_tools_catalog.py "$HOST:$REMOTE/server/"
  scp -q scripts/prepare_audio_tools.py "$HOST:$REMOTE/scripts/"
  [ $# -eq 0 ] || args=$(printf ' %q' "$@")
  remote "$(remote_env)python3 '$REMOTE/scripts/prepare_audio_tools.py' --root $(printf %q "$folder")$args"
}

install_only_mode() {
  local arg
  for arg in "$@"; do
    case "$arg" in
      --) return 1 ;;
      --check|--only|-h|--help) return 0 ;;
    esac
  done
  return 1
}

if [ "$TARGET" = models ]; then deploy_models "$@"; exit; fi
if [ "$TARGET" = audio-tools ]; then deploy_audio_tools "$@"; exit; fi
if [ "$TARGET" = install ]; then
  install_machine "$@"
  # Help, check or partial runs only report or prepare; a full install goes on to deploy.
  if install_only_mode "$@"; then exit; fi
fi
[ "$TARGET" = server ] || deploy_web
[ "$TARGET" = web ] || deploy_server
echo "==> done: http://${HOST#*@}:$PORT"
case "${H3_HTTPS:-}" in
  1|[Tt][Rr][Uu][Ee]|[Yy][Ee][Ss]|[Oo][Nn])
    echo "==> HTTPS: https://${HOST#*@}:${H3_HTTPS_PORT:-8443} (CA cert: http://${HOST#*@}:$PORT/ca.crt)"
    ;;
esac
