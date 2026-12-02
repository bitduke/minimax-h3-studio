# Short Series production workflow

A Short Series is a collection of independent episodes under a shared theme or format. Each episode combines multiple short clips into a complete story and runs longer than 15 seconds. Viewers can watch the episodes in any order. The series may reuse characters, locations, and a visual style.

Choose the runtime for each episode based on the format and the user's brief. A commerce episode might run 30–45 seconds, while a life-story vlog can run 8–10 minutes. Short Series sits between 5–15-second Micro Videos and a Long-Form Film whose story progresses through consecutive episodes.

## Series styles

When a brief names a series style, use its creative and delivery choices alongside this workflow.

- Cartoon fables about ridiculed inventions and scientific reversals. [Science Fables](short-series-styles/science-fables.md)
- Historical figures telling their lives through a selfie camera. [Life Story Vlog](short-series-styles/life-story-vlog.md)
- Story-first product videos with a short, visible product payoff. [Creative Commerce Video](short-series-styles/commerce-video.md)

## Required directory structure

Use `outputs/short-series-<project-name>/` for a new series. Keep the `short-series-` prefix, use a filesystem-safe project name, and record the full display name in `00_project.md`. Use an existing project path as given.

```text
outputs/short-series-<project-name>/
  00_project.md
  refs/                              # Optional shared reference cards
    characters/<character-name>/
      card.md
      image.<ext>
    scenes/<scene-name>/
      card.md
      image.<ext>
  episodes/
    001-<episode-name>/
      00_episode.md
      shots/
        001-<shot-name>/
          prompt.md
          source.mp4
        002-<shot-name>/
          ...
      episode.clean.mp4
      episode.mp4
      subs/
        transcript.md
        transcript.asr.json          # When returned by Studio
        source.reviewed.srt          # When the episode has dialogue
        translation.<language>.srt   # Each requested subtitle translation
    002-<episode-name>/
      ...
```

Use stable episode and shot numbers padded to at least three digits. New episodes take the next number after the highest existing one. Keep an episode's clips and deliverables inside its own directory. Record shared reference and keyframe paths relative to the project root.

### Project record

Write `00_project.md` before submitting jobs. Include the series name, description and shared theme, landscape (16:9) or portrait (9:16), and dialogue language. Record `No dialogue` for a speech-free series and list any requested subtitle languages. Keep one voice description per recurring speaker or narrator so later episodes can reuse it.

Shared character and scene cards are optional. Keep each card's selected image together with its role, name, and description in `card.md`. For generated references, record the image model, exact prompt, and selected job ID in the card. Give revised references distinct paths when earlier episodes still use the original.

### Episode record

| File | Content |
| --- | --- |
| `00_episode.md` | Episode title, standalone story, dialogue or narration and each speaker's voice description, target and actual runtime, ordered shot list, joins or trims, post-production job IDs, and the next unfinished step |
| `shots/<shot>/prompt.md` | Exact submitted prompt, generation mode, model, seed, resolution, aspect ratio, requested duration, ordered references or keyframes, and job IDs with the accepted take marked |
| `shots/<shot>/source.mp4` | Accepted original shot |
| `episode.clean.mp4` | Complete 24 fps edit before subtitle muxing |
| `episode.mp4` | Final episode with the applicable selectable subtitle tracks |
| `subs/` | Reviewed transcript of the assembled episode, available raw ASR export, reviewed source cues, and requested translations. Record confirmed silence as `No dialogue` in `transcript.md`. |

## Start from requirements and a document

Read the supplied document together with the user's requirements. Use them to choose the series theme, orientation, dialogue language, number of episodes, target episode lengths, and any requested subtitle languages. Create the project directory and write `00_project.md`.

For each requested episode, write its complete story and ordered shot list in `00_episode.md` before generating. Give the story its own setup, development, and payoff. Plan shots of about 5–15 seconds each, then produce and finish the episode in its numbered directory.

## Continue from an existing series and a document

Read the supplied document and the existing `00_project.md`. Inspect the episode records, finished episodes, and recorded jobs to learn what has been covered and which work is still open. Reuse approved references and completed shots that fit the brief.

Continue in the same series directory. Resume the requested unfinished work from its recorded clips and jobs, and append new independent episodes with new numbers. Keep the paths of completed episodes stable. When revising an episode, rebuild from its accepted source clips and replace the previous `episode.mp4` after the new version passes review. Refresh the transcript and subtitles when the edit or dialogue changes.

## Default models

Use the listed model for each task whenever the user has neither specified a model nor asked to change it. Start production with these defaults without asking the user to choose a model.

| Task | Default model | Studio setting |
| --- | --- | --- |
| Image generation and editing, including reference cards and keyframes | Ming Image 0.2 Design | `image_model=ming-image-02-design` |
| Text-to-video and first-frame or first-and-last-frame video | MiniMax-H3 4-step Turbo LoRA with all-step sparse attention | `lora=larryvrh-v4-sparse` |
| Reference-to-video | Pika H3 Flex Ref2VA with all-step sparse attention | `lora=pika-flex-ref2va-sparse-all` |

## MiniMax-H3 video prompts

Follow the shared H3 prompt rules for shot description, dialogue, and sound. Use the example that matches the generation mode. [H3 prompt design](directing-workflow.md#6-h3-prompt-design-self-contained-official-format-and-project-template)

- **Text to video** uses a self-contained description of the action, camera, and sound. [Text-to-video example](api.md#text-to-video)
- **Image to video** starts from what the chosen frame actually shows and describes how the shot unfolds. [First-frame prompt template](directing-workflow.md#fast-mode-prompt-layout)
- **Reference to video** uses the six-section format and keeps subject tags matched to the uploaded references. [Reference prompt template](directing-workflow.md#official-format-essentials-reference-mode)

### Continuity across clips

Use **reference-to-video (R2V)** whenever character or scene consistency must carry across multiple generated clips. Attach references for the location and **every character still in the scene, including silent characters**. In the next prompt, repeat each character's position, posture, and action as the scene continues. Reuse the approved images and match each `<Subject N>` to its actual `<Picture N>` in upload order.

Compare the last frame of the outgoing clip with the start of the incoming clip. Regenerate a take if a character who should be visible disappears or their blocking changes without a planned movement. [Planning clip joins](directing-workflow.md#design-the-joins-before-rendering)

Studio accepts up to **six reference images per R2V job**. When more are needed, plan a story beat that changes who is present or use a clear group image that identifies every person it covers. Keep the cast complete in every continuing scene. [Studio video parameters](api.md#parameters)

## Generate and finish each episode

Follow the Studio API guide for video generation and transcription, and the directing workflow for audio-aligned assembly and subtitle timing and muxing. [Studio API guide](api.md) and [Directing workflow](directing-workflow.md)

1. Have the video model generate the dialogue and narration with each shot. In the video prompt, write the lines in the intended language and specify each speaker's voice type, timbre, pacing, and delivery. Repeat the same core voice description whenever that speaker returns. Review voice consistency across takes.
2. Assemble the accepted takes in episode order into `episode.clean.mp4` at 24 fps. Check the joins and confirm the runtime exceeds 15 seconds and fits the brief.
3. Transcribe the clean edit with Qwen3-ASR. Review the actual speech, prepare source subtitles and any requested translations, and embed the tracks as selectable subtitles in `episode.mp4`. Keep the SRT files alongside the transcript.
4. Review the episode as a standalone story and check subtitle sync. Record the final runtime and job IDs in `00_episode.md`.
