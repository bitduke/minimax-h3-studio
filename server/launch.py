"""Select the configured inference interpreter, with a lightweight setup fallback."""

import os
import subprocess
import sys
from pathlib import Path

from server_settings import ServerSettings

HERE = Path(__file__).resolve().parent


def main():
    os.environ.setdefault("H3_BOOTSTRAP_PYTHON", sys.executable)
    chosen = ServerSettings.from_env().python
    python = sys.executable
    if chosen and chosen != Path(python).absolute():
        try:
            probe = subprocess.run(
                [str(chosen), "-I", "-c", "import aiohttp; from PIL import Image"],
                cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8,
            )
        except (OSError, subprocess.TimeoutExpired):
            probe = None
        if probe is not None and probe.returncode == 0:
            python = str(chosen)
            os.environ.pop("PYTHONPATH", None)
            os.environ.pop("PYTHONHOME", None)
            os.environ["PATH"] = str(chosen.parent) + os.pathsep + os.environ.get("PATH", "")
    os.execv(python, [python, str(HERE / "app.py")])


if __name__ == "__main__":
    main()
