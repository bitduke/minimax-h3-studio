"""Make the container model layout writable where the mounted volume permits it."""

import errno
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))

from audio_tools_catalog import FILES


def main():
    links = [Path(os.environ["H3_COMFYUI"]) / "models", Path(os.environ["H3_AUDIOCPP_DIR"]) / "models"]
    tools = Path(os.environ["H3_AUDIO_TOOLS_DIR"])
    links.extend(tools / tool / folder for tool, bundles in FILES.items() for _, _, folder, _ in bundles)
    for link in links:
        if not link.is_symlink():
            continue
        try:
            link.resolve().mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            if exc.errno not in (errno.EACCES, errno.EROFS):
                raise
    os.execv(sys.executable, [sys.executable, str(ROOT / "server/app.py")])


if __name__ == "__main__":
    main()
