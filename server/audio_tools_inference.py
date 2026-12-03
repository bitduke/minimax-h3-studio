"""Entry point executed in one of the two isolated model environments."""

import json
import subprocess
import sys
import wave
from pathlib import Path
from types import SimpleNamespace

from audio_tools_catalog import (
    COVER_SECONDS,
    EDIT_SECONDS,
    REFERENCE_SECONDS,
    ffmpeg_path,
)


def stage(work, name):
    temporary = work / "stage.new"
    temporary.write_text(name, encoding="ascii")
    temporary.replace(work / "stage")


def pcm(ffmpeg, source, output, rate, channels, limit=None):
    command = [
        ffmpeg,
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-protocol_whitelist",
        "file,pipe",
        "-i",
        str(source),
        "-map",
        "0:a:0",
        "-ar",
        str(rate),
        "-ac",
        str(channels),
        "-c:a",
        "pcm_s16le",
    ]
    if limit is not None:
        # Decode just enough to catch incorrect or missing upload duration metadata.
        command.extend(["-t", str(limit + 1)])
    subprocess.run([*command, str(output)], check=True)
    with wave.open(str(output), "rb") as decoded:
        count = decoded.getnframes()
    if not count or (limit is not None and count > (limit + 0.05) * rate):
        raise ValueError(
            f"Decoded audio must have samples and last no more than {limit} seconds"
        )
    return count


def mix_cover(voice, backing, sample_count, vocal_gain_db=0):
    import numpy as np

    # Keep the source timeline, including any instrumental lead-in or tail.
    voice = np.pad(voice[:sample_count], (0, max(0, sample_count - len(voice))))
    mix = voice
    if backing is not None:
        backing = backing[:sample_count]
        if len(backing) < sample_count:
            backing = np.pad(backing, ((0, sample_count - len(backing)), (0, 0)))
        mix = backing + voice[:, None] * (10 ** (vocal_gain_db / 20))
    peak = float(np.max(np.abs(mix)))
    if not np.isfinite(peak) or not np.any(voice):
        raise ValueError("SoulX-Singer returned an invalid or silent vocal track")
    if peak > 0.99:
        mix *= 0.99 / peak
    return mix


def cover(root, work, request, ffmpeg):
    import numpy as np
    import soundfile as sf
    import torch
    from cli.inference_svc import build_model, load_config, process
    from preprocess.tools.f0_extraction import F0Extractor

    torch.manual_seed(request["seed"])
    np.random.seed(request["seed"])
    source, reference = work / "source.wav", work / "reference.wav"
    isolated = request["source_type"] == "vocals"
    rate = 24000 if isolated else 44100
    sample_count = pcm(
        ffmpeg, request["media"], source, rate, 1 if isolated else 2, COVER_SECONDS
    )
    pcm(ffmpeg, request["reference"], reference, 24000, 1, REFERENCE_SECONDS)
    vocal = source
    backing = None
    if not isolated:
        stage(work, "separating")
        from preprocess.tools.vocal_separation.model import VocalSeparator

        karaoke = root / "preprocess/mel-band-roformer-karaoke"
        separator = VocalSeparator(
            sep_model_path=str(karaoke / "mel_band_roformer_karaoke_becruily.ckpt"),
            sep_config_path=str(karaoke / "config_karaoke_becruily.yaml"),
            der_model_path=None,
            der_config_path=None,
            device="cuda",
            use_der=False,
        )
        stems = separator.process(str(source))
        backing = stems.accompaniment.T.copy()
        vocal = work / "vocals.wav"
        sf.write(vocal, stems.vocals.T, stems.sample_rate, subtype="FLOAT")
        del separator, stems
        torch.cuda.empty_cache()

    stage(work, "pitch")
    extractor = F0Extractor(
        model_path=str(root / "preprocess/rmvpe/rmvpe.pt"), device="cuda"
    )
    reference_f0, vocal_f0 = work / "reference.npy", work / "vocal.npy"
    for path, output in ((reference, reference_f0), (vocal, vocal_f0)):
        pitch = extractor.process(str(path), f0_path=str(output))
        if not np.any(pitch > 0):
            label = "Reference" if path == reference else "Source"
            raise ValueError(f"{label} audio has no detectable sung pitch")
    del extractor
    torch.cuda.empty_cache()

    stage(work, "converting")
    config = load_config(str(root / "source/soulxsinger/config/soulxsinger.yaml"))
    model = build_model(
        str(root / "weights/model-svc.pt"), config, device="cuda", use_fp16=True
    )
    process(
        SimpleNamespace(
            device="cuda",
            save_dir=str(work),
            use_fp16=True,
            auto_shift=False,
            pitch_shift=0,
            prompt_wav_path=str(reference),
            prompt_f0_path=str(reference_f0),
            target_wav_path=str(vocal),
            target_f0_path=str(vocal_f0),
        ),
        config,
        model,
    )

    stage(work, "mixing")
    converted = work / "converted.wav"
    pcm(ffmpeg, work / "generated.wav", converted, rate, 1)
    voice, _ = sf.read(converted, dtype="float32")
    sf.write(
        work / "output.wav",
        mix_cover(voice, backing, sample_count, request.get("vocal_gain_db", 0)),
        rate,
        subtype="PCM_16",
    )


def edit(root, work, request, ffmpeg):
    from auk.infer.infer_auk import AukInfer, save_audio

    source = work / "source.wav"
    pcm(ffmpeg, request["media"], source, 24000, 1, EDIT_SECONDS)
    stage(work, "editing")
    model = AukInfer(
        str(root / "weights/config.yaml"),
        str(root / "weights/auk_flash.safetensors"),
        qwen_path=str(root / "qwen"),
        device="cuda",
        cpu_offload=True,
    )
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": request["instruction"]},
                {"type": "audio", "audio": str(source)},
            ],
        }
    ]
    output, rate = model.generate(messages, seed=request["seed"])
    edited = work / "edited.wav"
    save_audio(output, rate, str(edited))
    pcm(ffmpeg, edited, work / "output.wav", rate, 1)


def main():
    root, work = (Path(raw).resolve() for raw in sys.argv[1:])
    sys.path.insert(0, str(root / "source"))
    request = json.loads((work / "request.json").read_text(encoding="utf-8"))
    ffmpeg = ffmpeg_path()
    if ffmpeg is None:
        raise RuntimeError("The audio tools require a working FFmpeg executable")
    {"cover": cover, "audio_edit": edit}[request["mode"]](root, work, request, ffmpeg)


if __name__ == "__main__":
    main()
