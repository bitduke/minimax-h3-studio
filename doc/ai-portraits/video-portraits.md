# Portrait Video Prompting Guide for MiniMax-H3 (`t2v` / `i2v` / `r2v`)

Distilled agent reference for creating vertical 10-second East Asian portrait videos with MiniMax-H3 Studio across four validated styles — **Swimwear Summer Film** ([swimwear-portraits.md](swimwear-portraits.md)), **Phone-Covering-Face Mirror Selfie** ([mirror-selfie-portraits.md](mirror-selfie-portraits.md)), **Candid 35mm Film Portraits** ([candid-film-portraits.md](candid-film-portraits.md)), and **Late-Night Front-Camera Bedtime Selfie** — supporting **Text-to-Video (`t2v`)**, **First-Frame Image-to-Video (`i2v`, recommended for peak realism)**, and **Reference-to-Video (`r2v`)**.

Follows the model, resolution, and prompt contract in [../directing-workflow.md](../directing-workflow.md).

## Standard Settings & Mode Selection

| Mode | Endpoint fields | Default `lora` | Resolution & Aspect | When to use |
| --- | --- | --- | --- | --- |
| **First-Frame (`i2v`, best quality)** | `prompt` + `image=@frame.png` | `larryvrh-v4-sparse` | `768p`, `aspect_ratio=image` | Compose & inspect an ultra-realistic first frame with `ming-image-02-design` (`9:16` or `3:4`) first, then animate it — strongest control over face, wardrobe, phone occlusion, and skin texture |
| **Text-to-Video (`t2v`)** | `prompt`, no image | `larryvrh-v4-sparse` | `768p`, `9:16` (`768×1344`) | Fast direct concept generation with no image step |
| **Reference (`r2v`)** | `prompt` + `ref_image=@char.png` (up to 6) | `pika-flex-ref2va-sparse-all` | `768p`, `9:16` (`768×1344`) | Keeping one consistent model identity across multiple scenes, angles, or outfits |

- **Duration grid**: Request `duration=10` (snaps to 243 frames = **10.125 s** at 24 fps). Always state the actual duration (`10.125-second`) in the prompt.
- **No sampler/steps overrides**: Both default LoRAs run with their fixed sampling contracts.
- **CLI submission gotcha**: Because `i2v` prompts begin with `<Picture 1>`, always pass `--form-string "prompt=..."` (or read from a file with `-F 'prompt=<file.txt'`) in `curl` — `-F "prompt=<Picture 1>..."` causes `curl` to interpret `<` as a file path.
- **Shared visual rules**:
  - Always use **`petite, slender`**, **`slim narrow waist`**, **`delicate collarbones`**, **`slender arms`**, **`lean legs`**. **Never** use `curvy`, `voluptuous`, or `full-figured`.
  - Prefer lightweight, flattering warm-weather or intimate loungewear (bikinis, satin/lace slips, halter or off-shoulder crop tops, sheer unbuttoned shirts, cotton lace camisole pajamas); avoid bulky sweaters unless explicitly requested.
  - Always include `No readable text, subtitles, captions, logos or watermarks.` and `No internal cut.`

## First-Frame Inspection Rule (`i2v`)

When running Ming Image → H3 `i2v`:
1. Generate the first frame with `ming-image-02-design` at `9:16` (or `3:4` for `864×1184` output).
2. **Visually inspect the PNG before writing the video prompt**: pick a calm, natural resting frame (avoid frozen mid-splash hands blocking the lens or unwanted corner date stamps if you want a clean clip), verify hands/fingers, body build, and (for mirror selfies) dead-center face occlusion.
3. Write `<Picture 1> is the first frame: ...` from what the selected image **actually shows** (exact hand holding the phone, exact necklace/hair/background objects), so H3 continues cleanly instead of fighting the opening frame.

## 10-Second Motion & Audio Architecture

MiniMax-H3 shines on **single-take physical continuity + synchronized native audio**. Divide every 10.125 s clip into **three smooth beats** in plain English prose (never use `[Shot 1, 00:00-00:05]`):

1. **0–3.5 s (Establish & Breathe)**: Opening framing, ambient motion (breeze, water, candle flicker, washer drums), relaxed posture, subtle handheld breathing sway.
2. **3.5–7 s (One Clear Observable Beat)**: One grounded human micro-action (name which hand moves and what reacts — hair, silk, water, camera button). Never stack multiple big actions.
3. **7–10 s (Settle & Hold)**: Natural reaction/smile or poised resting finish while ambient motion continues cleanly.

### Style-by-Style Motion, Camera & Audio Recipes

| Portrait Style | Camera & Motion Formula | Native `overall_soundscape` |
| --- | --- | --- |
| **1. Swimwear Summer Film** | Handheld water-bob / slow walking shoreline track / shower close-up; slow shoulder turn, smoothing drenched hair, gentle splash; backlit water sparkles | Pool lapping & splashes, gentle beach surf & wet footsteps, crisp outdoor shower spray, distant summer cicadas, soft natural laugh/exhale (`non_diegetic_music: N/A`) |
| **2. Phone-Covering-Face Mirror Selfie** | Vertical handheld micro-sway (`head to hips / mid-thigh`); **mandatory video anchor**: *"Throughout the entire clip, she keeps the smartphone held squarely over the center of her face, completely covering her eyes, nose, and mouth"*; subtle hip shift, strap or hair adjustment, pause steady for photo | Quiet fitting-room / bathroom / bedroom tone, delicate silk satin or cotton rustle, faint shower drip or muffled city hum, gentle breath, one crisp smartphone shutter click near 8–9 s (`N/A`) |
| **3. Candid 35mm Film Portraits** | Golden-hour backlight / airy cyan rooftop sky / retro mint fluorescent; wind-whipped hair, instant-camera shutter press & lower, earbud handoff, rooftop arms outstretched; relaxed smiles, zero cartoon clowning | Summer breeze in grass or rooftop wind, mechanical instant-camera shutter click + whir, steady coin-laundromat washer hum, sneaker tap, warm natural laughter (`N/A` or very faint acoustic guitar) |
| **4. Late-Night Front-Camera Bedtime Selfie** | Tight tilted 26mm iPhone front-camera close-up on a fluffy cream sherpa pillow; cluttered dim bedside shelf (skincare tubes, books, glowing candle) in upper corner; low-light smartphone ISO noise & subtle skin sheen; **micro-motion only** (slow blink, brief glance down at screen then back to lens, soft exhale into sleepy half-smile, brief fingers brushing one wispy bang off nose/cheek, nestling deeper into pillow) | Ultra-quiet midnight bedroom room tone, subtle rustle of hair and cheek shifting on plush pillow, one faint quiet sleepy breath near the phone mic (`N/A`) |

## Exact Prompt Templates for All Three Modes

### Mode 1: Text-to-Video (`t2v`, `lora=larryvrh-v4-sparse`)

Uses three sections: `integrated_multimodal_description`, `overall_soundscape`, `non_diegetic_music`.

```text
integrated_multimodal_description: Live-action candid 35mm Japanese photobook film style, warm late-afternoon golden-hour backlight creating a glowing rim light around wind-blown dark hair, shimmering liquid-gold river bokeh, fine analog grain, authentic unretouched skin. No readable text, subtitles, captions, logos or watermarks.
[Shot 1] A continuous 10.125-second vertical 9:16 handheld medium shot on a sunlit riverside park lawn. A petite, slender young East Asian girl in her early 20s with a slim narrow waist, delicate collarbones, and loose wind-blown dark hair lies playfully on her stomach on a yellow-and-white gingham picnic blanket, propped up on her elbows, wearing a fitted white lace-trimmed spaghetti-strap camisole and high-waisted light denim shorts.
During the first four seconds, warm breeze lifts glowing strands of her hair as she raises a cream instant camera up to her right eye, aiming the lens straight back at the photographer while her left eye crinkles in a warm smile.
Between four and six seconds, her index finger presses the shutter button with a crisp mechanical click and brief flash glint.
From six to ten seconds, she lowers the camera onto the blanket, rests her chin lightly on her knuckles, and laughs warmly at the camera as golden sunlight shimmers across the river behind her. No internal cut.

overall_soundscape: Gentle late-afternoon breeze rustling riverside grass, soft water murmuring along the bank, a crisp mechanical instant-camera shutter click and faint motor whir, followed by a light warm laugh.

non_diegetic_music: N/A
```

```bash
curl -fsS -X POST "$STUDIO_URL/api/jobs" \
  -F 'prompt=<prompt_t2v.txt' \
  -F resolution=768p -F lora=larryvrh-v4-sparse -F aspect_ratio=9:16 -F duration=10
```

### Mode 2: First-Frame Image-to-Video (`i2v`, `lora=larryvrh-v4-sparse`)

Start from a selected Ming Image portrait (ideally generated at `9:16` or `3:4` in a calm opening pose so motion has room to unfold). Prefix `<Picture 1>` and use `detailed_description` + `overall_soundscape` + `non_diegetic_music`:

```text
<Picture 1> is the first frame: a petite, slender young East Asian woman in her early 20s with a tortoiseshell claw clip and black lace-trimmed satin slip dress stands in a warm boutique fitting room, holding a matte black smartphone squarely over the center of her face.

detailed_description:
Authentic raw vertical smartphone mirror-selfie video, warm overhead boutique fitting-room spotlighting, realistic natural skin sheen, genuine fabric physics on silk satin, subtle low-light iPhone grain. No readable text, subtitles, captions, logos or watermarks.
[Shot 1] A continuous 10.125-second vertical shot starting exactly from <Picture 1>, with no internal cut. Throughout the entire clip, she keeps the matte black smartphone held squarely over the center of her face, completely covering her eyes, nose, and mouth.
During the first three seconds, she subtly shifts one hip to the side as warm overhead light glides across the black satin and her collarbone.
Between three and seven seconds, her free left fingers lightly adjust the thin strap on her bare shoulder and smooth the satin along her narrow waist, then briefly touch her silver collarbone pendant.
From seven to ten seconds, she lowers her left hand beside her hip and holds a poised, alluring silhouette while steadying the phone to capture a photo.

overall_soundscape: Quiet fitting-room room tone, soft rustle of silk satin fabric, gentle breathing, and one crisp smartphone camera shutter click near eight seconds.

non_diegetic_music: N/A
```

```bash
curl -fsS -X POST "$STUDIO_URL/api/jobs" \
  -F 'prompt=<prompt_i2v.txt' \
  -F resolution=768p -F lora=larryvrh-v4-sparse -F aspect_ratio=image -F duration=10 \
  -F image=@selected_portrait.png
```

### Mode 2B: Late-Night Front-Camera Bedtime Selfie (`i2v`, peak micro-realism)

First generate a `9:16` Ming Image close-up (tilted lying-in-bed perspective, fluffy cream sherpa pillow, white lace camisole, silver snowflake pendant, dim cluttered bedside shelf with skincare tubes/books/candle, unretouched real skin sheen & subtle moles), then animate with restrained micro-motion:

```text
<Picture 1> is the first frame: a petite, slender young East Asian woman in her early 20s lies nestled sideways into a fluffy cream plush sherpa pillow at night in a dim bedroom, wearing a white lace-trimmed cotton camisole pajama, a sparkling silver snowflake pendant necklace and a tiny silver star stud earring, her long dark hair pooling on the pillow with wispy bangs crossing her forehead as she gazes quietly into a tilted front-facing smartphone camera, with skincare tubes, stacked books and a glowing lit scented candle on the dim wooden bedside shelf in the upper-right corner.

detailed_description:
Authentic raw vertical front-facing smartphone selfie video filmed late at night in a dim cozy bedroom, natural iPhone front-camera wide-angle intimacy, warm amber candlelight and bedside glow mixed with faint phone-screen catchlights in her dark eyes, realistic low-light smartphone ISO noise, completely unretouched real skin sheen and tiny natural beauty marks. No readable text, subtitles, captions, logos or watermarks.
[Shot 1] A continuous 10.125-second vertical handheld front-camera close-up starting exactly from <Picture 1>, with no internal cut.
During the first three and a half seconds, she lies comfortably against the fluffy cream pillow looking quietly and sleepily into the front lens, blinking slowly once while the candle flame on the upper-right shelf flickers almost imperceptibly and the handheld smartphone exhibits tiny natural breathing micro-sway.
Between three and a half and seven seconds, her eyes glance briefly down toward the phone screen as if checking the framing, then lift gently back into the lens; her lips part slightly with a quiet soft exhale into a faint, sleepy warm smile as her slender fingers briefly enter from the lower left to brush a single wispy strand of bangs gently off her bridge of nose and cheek before leaving frame.
From seven to ten seconds, she nestles her cheek a fraction deeper into the soft plush sherpa pillow, tilting her head minutely so warm bedside light glints softly off the silver snowflake pendant on her collarbone, blinking lazily once more with calm late-night intimacy as the handheld camera breathes gently to a peaceful close.

overall_soundscape: Ultra-quiet late-night bedroom room tone, subtle soft rustling of hair and cheek shifting against the fluffy plush pillow, one faint quiet sleepy breath near the smartphone microphone, and calm midnight stillness.

non_diegetic_music: N/A
```

```bash
curl -fsS -X POST "$STUDIO_URL/api/jobs" \
  --form-string "prompt=$(cat prompt_i2v.txt)" \
  -F resolution=768p -F lora=larryvrh-v4-sparse -F aspect_ratio=image -F duration=10 \
  -F image=@selected_portrait.png
```

### Mode 3: Reference-to-Video (`r2v`, `lora=pika-flex-ref2va-sparse-all`)

Use when preserving the same model identity (and optionally a frozen location) across a multi-clip portrait reel. Uses the official six-section Ref2VA format; upload via `ref_image` only (never `image`):

```text
subject_definitions:
<Subject 1> is a petite, slender young East Asian woman in her early 20s with a slim narrow waist, delicate collarbones, natural translucent skin, and dark wispy hair, shown in <Picture 1>. This image supplies her facial identity and slender build only.

summary:
[reference generation] A continuous 10.125-second vertical 9:16 candid film clip follows <Subject 1> walking barefoot along a golden-hour tropical beach shoreline and glancing back warmly over her shoulder.

retention_analysis:
<Subject 1> (appears in [Shot 1]): fully_preserved - Preserve her exact facial features, hair texture, and petite slender proportions from <Picture 1>; replace the portrait backdrop with the golden-hour beach setting and dress her in the black tie-side bikini described below.

detailed_description:
Live-action candid 35mm summer film style, warm late-afternoon golden-hour backlight, glowing rim light on wet hair and shoulders, soft analog halation, fine film grain, natural unretouched skin. No readable text, subtitles, captions, logos or watermarks.
[Shot 1] A continuous 10.125-second vertical 9:16 handheld medium shot following slightly behind <Subject 1> walking barefoot through shallow sparkling seawater at sunset. Her damp dark hair is tied in a loose messy bun with stray wet strands framing her neck, and she wears a minimalist black tie-side string bikini.
During the first four seconds, she strolls slowly along the shallow surf away from the camera as gentle white foam washes over her ankles and golden backlight outlines her slender shoulders.
Between four and seven seconds, she slows and turns smoothly over her right shoulder toward the camera with a natural sunlit smile while sea breeze lifts wispy strands across her cheek.
From seven to ten seconds, she pauses in the glowing surf, brushing stray hair behind her ear with a quiet warm laugh as golden reflections dance on the water behind her. No internal cut.

overall_soundscape: Soft rhythmic ocean waves washing over wet sand, light footsteps splashing through shallow water, gentle coastal breeze, and a soft natural laugh.

non_diegetic_music: N/A
```

```bash
curl -fsS -X POST "$STUDIO_URL/api/jobs" \
  -F 'prompt=<prompt_r2v.txt' \
  -F resolution=768p -F lora=pika-flex-ref2va-sparse-all -F aspect_ratio=9:16 -F duration=10 \
  -F ref_image=@model_card.png
```

## Anti-Patterns for Portrait Video

- **Drifting phone in mirror-selfie videos**: Always repeat *"Throughout the entire clip, she keeps the smartphone held squarely over the center of her face, completely covering her eyes, nose, and mouth"* — otherwise H3 may lower the phone partway through to reveal a face.
- **Big exaggerated motion in close-up selfies**: For bedtime front-camera close-ups, large head turns or wide gestures break realism immediately. Stick to micro-motions (slow blink, subtle gaze check on screen, faint sleepy smile, brushing one hair strand).
- **Overstuffed timelines**: Keep a 10 s clip to one continuous camera path and one clear gesture/reaction; avoid asking for multiple locations, outfit changes, or fast whip-pans.
- **Forgetting `overall_soundscape`**: Leaving soundscape blank lets the model hallucinate stray chatter or unwanted pop tracks. Always specify grounded ambience (water, wind, room tone, shutter click, washer hum).
- **Mixing `image` and `ref_image`**: On this server, `i2v` uses `image` with `larryvrh-v4-sparse`; `r2v` uses `ref_image` with `pika-flex-ref2va-sparse-all`. Never send both in the same request.
