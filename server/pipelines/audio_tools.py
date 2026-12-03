"""Run the standalone Python audio models under the Studio GPU worker."""

import json
import os
import signal
import subprocess
import tempfile
import time
import wave
from pathlib import Path

from audio_tools_catalog import TOOLS, installed, model_info

RUNNER = Path(__file__).resolve().parents[1] / "audio_tools_inference.py"
STAGES = {
    "preprocessing": 0.05,
    "separating": 0.16,
    "pitch": 0.32,
    "converting": 0.45,
    "editing": 0.16,
    "mixing": 0.93,
    "saving": 0.98,
}


def run(settings, job, output, on_progress, check):
    mode = job["mode"]
    model = TOOLS[mode]
    root = settings.audio_tools
    if not installed(root, model):
        raise RuntimeError(
            f"{model} is unavailable. Prepare it on the Studio server first."
        )
    options = job["audio_options"] or {}
    reference = options.get("reference_media")
    request = {
        "mode": mode,
        "media": str(settings.uploads / job["input_media"]),
        "reference": str(settings.uploads / reference) if reference else None,
        "source_type": options.get("source_type"),
        "vocal_gain_db": options.get("vocal_gain_db", 0),
        "seed": job["seed"],
        "instruction": job["prompt"],
    }
    model_dir = root / model
    env = {**os.environ, "PYTHONNOUSERSITE": "1", "HF_HUB_OFFLINE": "1"}
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    with tempfile.TemporaryDirectory(
        prefix=f".audio-{job['id']}-", dir=settings.data
    ) as directory:
        work = Path(directory)
        (work / "request.json").write_text(json.dumps(request), encoding="utf-8")
        logs = work / "inference.log"
        on_progress("preprocessing", STAGES["preprocessing"])
        check()
        with (
            logs.open("wb") as log,
            subprocess.Popen(
                [
                    str(model_dir / ".venv/bin/python"),
                    "-u",
                    str(RUNNER),
                    str(model_dir),
                    str(work),
                ],
                cwd=model_dir,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            ) as process,
        ):
            try:
                stage = "preprocessing"
                deadline = time.monotonic() + 1800
                while process.poll() is None:
                    check()
                    if time.monotonic() >= deadline:
                        raise TimeoutError(
                            "The audio model exceeded its 30-minute time limit"
                        )
                    try:
                        next_stage = (work / "stage").read_text().strip()
                    except FileNotFoundError:
                        next_stage = stage
                    if next_stage != stage and next_stage in STAGES:
                        stage = next_stage
                        on_progress(stage, STAGES[stage])
                    time.sleep(0.2)
                check()
            finally:
                if process.poll() is None:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait()
        if process.returncode:
            with logs.open("rb") as log:
                log.seek(max(0, logs.stat().st_size - 2500))
                message = log.read().decode(errors="replace").strip()
            raise RuntimeError(f"{model} failed\n{message}")
        on_progress("saving", STAGES["saving"])
        waveform = work / "output.wav"
        with wave.open(str(waveform), "rb") as audio:
            sample_rate = audio.getframerate()
            seconds = audio.getnframes() / sample_rate
            channels = audio.getnchannels()
        if seconds <= 0:
            raise ValueError("The audio model returned an empty waveform")
        check()
        waveform.replace(output)
    return {
        "seconds": seconds,
        "sample_rate": sample_rate,
        "channels": channels,
        "models": model_info(mode, options),
    }
