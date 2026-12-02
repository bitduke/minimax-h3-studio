# Long-Form Film production workflow

One Long-Form Film project produces one continuous film or serialized drama. Its episodes are consecutive parts of the same story and play in order. An episode can end at an unresolved turn that the next episode takes up.

Aim for **1–3 minutes per episode**, using story beats to choose the breakpoints. Follow a specific episode length if the user requests one. Total runtime follows how far the story is serialized. A project may run under an hour or span several hours.

## Film and drama styles

Use the relevant style alongside this workflow.

- Natural performances, a consistent film look, and ensemble staging. [Live-Action Drama](long-form-film-styles/live-action-drama.md)
- Hand-drawn 2D art direction, expressive silhouettes, and illustrated settings. [Comic Drama](long-form-film-styles/comic-drama.md)

## Required directory structure

Use `outputs/long-form-film-<project-name>/` for a new project. Keep the `long-form-film-` prefix, use a filesystem-safe project name, and record the full display name in `00_project.md`. Use an existing project path as given.

```text
outputs/long-form-film-<project-name>/
  00_project.md
  01_story.md
  02_bible.md
  03_film_timeline.md
  refs/
    characters/<character-name>/<version>/
      card.md
      image.<ext>
    scenes/<scene-name>/<version>/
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
      episode.mp4                     # When an episode is delivered separately
      subs/                           # For separately delivered episode subtitles
    002-<episode-name>/
      ...
  film.clean.mp4
  film.mp4
  subs/
    transcript.md
    transcript.asr.json               # When returned for one uninterrupted ASR job
    asr/<part-number>.json            # When transcription was split
    source.reviewed.srt               # When the film has dialogue
    translation.<language>.srt        # Each requested subtitle translation
```

Use stable episode and shot numbers padded to at least three digits. Record reference and keyframe paths relative to the project root.

### Project and episode records

| File | Content |
| --- | --- |
| `00_project.md` | Work setting and production brief. Record the title, genre, world, era, locations, premise, relevant world rules, visual approach, landscape or portrait orientation, dialogue language, target runtime when known, and requested subtitle languages. |
| `01_story.md` | Story introduction and episode index. Summarize the premise, central conflict, and character arcs. Record the story route, numbered episode outlines, and the ending when defined. For novel adaptations, also record chapter batches, source ranges, and the next unread or unused passage. Track unresolved threads in an ongoing serial. |
| `02_bible.md` | Main characters and continuity bible. Record each lead's identity, role, motivation, key relationships, and voice. Index shared characters, scenes, props, and versioned reference paths, including where each version first applies. |
| `03_film_timeline.md` | Ordered episodes and accepted shot paths, film offsets, join and trim decisions, runtime, render and transcription status, and the next unfinished step |
| `episodes/<episode>/00_episode.md` | Episode plot and storyboard. Describe what happens from opening state to ending, including the key turn, dialogue, ordered shots, source range or original story beat, character and scene card versions, and the handoff to the next episode. |
| `episodes/<episode>/shots/<shot>/prompt.md` | Exact submitted prompt, mode, model, seed, resolution, aspect ratio, requested duration, ordered references or keyframes, job IDs, and the accepted take |

At every episode boundary, record the story time, location, all characters still present, their positions, and any costume, prop, or scene changes that affect the next episode. Include silent characters and those temporarily outside the frame. When a sequence crosses the boundary directly, record the outgoing action and camera state so the next shot can pick it up.

## Break the story into episodes

Choose the route based on the supplied material and whether the complete plot can fit in one working context. Use episode counts as planning estimates.

### Very long novel adaptation

Work from the existing novel in source order, one analysis batch at a time. A long adaptation can run to hundreds of episodes.

1. Analyze **at most 30 source chapters per batch**, including any chapters reread or consulted ahead. Use the project notes to carry forward established facts, character relationships, and unresolved threads.
2. Use that batch to build the storyboard and settle episode boundaries. Split at dramatic beats that fit the 1–3 minute target. A source chapter can supply part of an episode or several episodes. Create the numbered episode folders and write the plot and ordered shots in each `00_episode.md`.
3. Prepare and register the character and scene cards needed for those episodes. Record the source span for each episode, the batch's last analyzed chapter, and the exact passage from which to resume. Finish the current breakdown before starting the next analysis batch.

### Short novel or original serial

Read the full text of a short novel before splitting it into episodes. For an original payoff-driven drama, develop the complete plot from the user's brief, including escalating setbacks, reversals, and payoffs. Plan the beginning, ending, and episode turns together. A run of roughly 60–120 episodes is one possible scale. Set the count from the story.

For either route, put the actual plot in each `00_episode.md` before generating its shots. Carry in the previous episode's ending and give the next episode a clear handoff.

## Share and version character and scene cards

Keep the approved cards under the project's shared `refs/characters/` and `refs/scenes/` directories. Register their paths in `02_bible.md` and reuse the matching versions across episodes. Each card records the subject, its current appearance or state, and the approved image. For generated images, also record the model, exact prompt, and selected job ID.

Create a card before a new character or scene first appears. Create a new character-card version when the story changes a character's age, hairstyle, costume, injury, or another lasting visual trait. Create a new scene-card version when the setting changes in a way later shots must preserve, such as a room being damaged or rearranged. When a story event changes both, version both cards. Keep earlier versions with their original paths and record the episode or scene where the new version starts. Use the versions listed in `00_episode.md` when submitting its shots.

## Start from requirements and a document

Read the supplied document and user requirements together. Create the project directory and write `00_project.md`. Choose the story route and record the breakdown in `01_story.md`. Establish the recurring references and voices in `02_bible.md`. Record the planned episode order in `03_film_timeline.md` and write the first episode's plot and ordered shots before generation.

Produce the requested episodes in story order. Plan individual shots of about 5–15 seconds within the 1–3 minute episode target. Check the joins within each episode and review every episode boundary against both adjacent scenes. Save the accepted shots and record their place in the full film timeline.

## Continue from an existing project and a document

Read the supplied document and all four project records. Inspect the completed episodes, in-flight job IDs, and the accepted shot immediately before the point where work resumes. For a novel adaptation, resume at the recorded source passage. Check the next planned story beats and any established ending so new scenes carry forward the story.

Continue in the same directory. Resume the requested unfinished episode or append the next planned one. Reuse accepted shots and approved reference versions. When the user requests a revision, update the affected shots and their timeline entries. Review adjacent episode joins and refresh subtitle timings for every affected edit.

## Default models and continuity

Use the listed model for each task whenever the user has neither specified a model nor asked to change it. Start production with those defaults without asking the user to choose a model.

| Task | Default model | Studio setting |
| --- | --- | --- |
| Image generation and editing, including reference cards and keyframes | Ming Image 0.2 Design | `image_model=ming-image-02-design` |
| Text-to-video and first-frame or first-and-last-frame video | MiniMax-H3 4-step Turbo LoRA with all-step sparse attention | `lora=larryvrh-v4-sparse` |
| Reference-to-video | Pika H3 Flex Ref2VA with all-step sparse attention | `lora=pika-flex-ref2va-sparse-all` |

Use **R2V** when a character or scene must stay consistent across clips or episodes. Include approved references for the location and **every character still in the scene, including silent characters**. Start from their established positions, posture, and action. When the dialogue moves to another speaker, keep the previous speaker in place unless the story calls for a movement or exit. Match `<Subject N>` to its `<Picture N>` in upload order.

Check cast and blocking on both sides of every join. Regenerate a take if someone who should remain in view disappears or changes position without a planned movement. [Planning clip joins](directing-workflow.md#design-the-joins-before-rendering)

R2V accepts up to **six reference images per job**. When more are needed, plan a story beat that changes who is present or use a clear group image that identifies every person it covers. Keep the cast complete in every continuing scene. [Studio video parameters](api.md#parameters)

Have the video model generate the dialogue and narration along with each shot. Put the exact lines in the intended language and repeat each speaker's core voice description across shots and episodes. Use the prompt format for the chosen generation mode. [MiniMax-H3 prompt design](directing-workflow.md#6-h3-prompt-design-self-contained-official-format-and-project-template)

## Assemble and finish the film

1. Assemble each episode from its accepted shots at 24 fps and review it in story order. Keep the clean episode edit. When the brief calls for separate episode delivery, save `episode.mp4` and that episode's transcript and subtitle files in its directory.
2. Use the approved shot files listed in `03_film_timeline.md` to assemble the full film, preserving the approved trims and episode order. Check episode joins and audio sync, then save the clean full-film edit as `film.clean.mp4`. [Directing workflow assembly](directing-workflow.md#10-assemble-the-entire-film)
3. Transcribe the audio of that final clean edit with Qwen3-ASR. If the edit needs to be split for ASR, keep exact film offsets for the parts in `03_film_timeline.md` and restore those offsets in the resulting cues. Verify the spoken text and cue times, then prepare the original-language SRT and any requested translations. Record confirmed absence of dialogue in `subs/transcript.md`. [Studio transcription API](api.md#8-transcription-qwen3-asr)
4. Save `film.mp4` with the applicable selectable subtitle tracks and keep the reviewed SRTs under `subs/`. Verify the full storyline, runtime, playback, and subtitle sync at episode joins. On a revised render, publish the new file to the same path after checking it and update the timeline and affected subtitles. [Directing workflow subtitle delivery](directing-workflow.md#13-embed-two-selectable-subtitle-tracks-and-deliver)
