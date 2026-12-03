# Micro Videos production workflow

Use this workflow for a themed collection of standalone stories. Each finished video runs 5–15 seconds and tells a complete story that makes sense on its own. Each video has its own prompt, source clip, RelayVSR 2× result, and transcription in the project's local `outputs/` directory.

## Required directory structure

Use `outputs/micro-videos-<project-name>/` for each new project. Keep the `micro-videos-` prefix, use a filesystem-safe project name, and record the full display name in `00_project.md`. When the user provides an existing project path, use that directory as given.

```text
outputs/micro-videos-<project-name>/
  00_project.md
  videos/
    001-<clip-name>/
      prompt.md
      source.mp4
      video.2x.mp4
      transcript.md
      transcript.asr.json   # When returned by Studio
      transcript.srt        # When verified timestamped dialogue is available
    002-<clip-name>/
      ...
  refs/                     # Optional reusable reference images and keyframes
```

Put every video in its own numbered directory under `videos/`. Use a stable numeric prefix padded to at least three digits and a short descriptive name. New videos take the next unused number after the highest existing one. Keep production material under this project directory. Reference paths in prompt files are relative to the project root.

### Project record

Create `00_project.md` before submitting video jobs. Record these fields in one file.

| Field | Content |
| --- | --- |
| Project name | Full display name |
| Description | The niche, premise, and what the videos in this project should have in common |
| Orientation | Landscape (16:9) or portrait (9:16) |
| Dialogue language | The intended spoken language, or `No dialogue` for a project without speech |

Record any recurring characters, settings, visual rules, and instructions from the user's brief when they affect future videos.

### Video record

| File | Required content |
| --- | --- |
| `prompt.md` | Clip title, generation mode, resolution, aspect ratio, requested duration, model or LoRA, seed, exact submitted prompt, and ordered reference files or keyframes when used. Record generation, upscale, and ASR job IDs as each is submitted, and mark the accepted generation. Record the actual duration and any unfinished step. |
| `source.mp4` | The selected original generation |
| `video.2x.mp4` | The final RelayVSR 2× result from that source |
| `transcript.md` | A checked transcript of the final video's actual spoken lines, in the original language. Record `No dialogue` after confirming a speech-free clip by listening. |
| `transcript.asr.json` | The original Studio ASR JSON export, when available |
| `transcript.srt` | Verified subtitle cues when ASR provides reliable timings for spoken lines |

## Start from requirements and a document

Read the supplied document and user requirements together. Use them to define the theme, count, content, orientation, and dialogue language. Ask only for missing decisions that materially affect the result. Reuse settings already specified.

Create `outputs/micro-videos-<project-name>/` and write its project introduction in `00_project.md` before submitting jobs. Produce the videos requested in the brief. Give each clip a setup, an action, and a payoff that fit within 5–15 seconds. Write `prompt.md` before generation, including the exact prompt and any ordered image references. Use the shared API settings and prompt conventions for text-to-video, image-to-video, and reference-to-video. Default to `larryvrh-v4-sparse` for text-to-video and image-to-video, and `pika-flex-ref2va-sparse-all` for reference-to-video, subject to the user's model choice. [Studio API](api.md) and [Directing workflow](directing-workflow.md).

Use the storytelling guide to plan a readable first action and a payoff that fits a single clip. [Short Video Storytelling](short-video-storytelling.md)

## Niches

- [Swimwear Portraits (泳装写真)](micro-videos-niches/swimwear-portraits.md)

## Continue from an existing project and a document

Read the supplied document and the designated `outputs/micro-videos-<project-name>/00_project.md`. Inspect the existing video directories, prompts, transcripts, and final clips before proposing or generating new ideas. Use them to identify covered topics, established creative choices, and unfinished work relevant to the request.

Continue production in that same directory using the supplied document. Reuse recorded job IDs to check work already submitted. If an accepted source exists and upscale or transcription is missing, finish that step from the existing source or final video. Preserve completed clips and their numbering, and append new standalone stories with the next numbers. Replace an existing result when the user specifically requests a revision to that clip.

## Generate, upscale, and transcribe each clip

Follow the [Studio API guide](api.md) for requests, model settings, job polling, and downloads.

1. Generate and review the clip, then save the accepted take as `source.mp4`. Account for Studio's frame rounding so the final video runs 5–15 seconds and tells a complete standalone story.
2. Upscale every accepted clip with RelayVSR 2× and save the playable result as `video.2x.mp4`.
3. Transcribe the final video's dialogue with Qwen3-ASR and check it against the audio. Save `transcript.md` and any available verified exports. Record `No dialogue` for a confirmed speech-free clip.
4. Record the job IDs and any unfinished steps in `prompt.md` so production can resume.
