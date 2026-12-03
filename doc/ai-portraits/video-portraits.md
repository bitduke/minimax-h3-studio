# Portrait Video Prompting Guide for MiniMax-H3 (`t2v` / `i2v` / `r2v`)

Distilled agent reference for creating vertical 10-second East Asian portrait videos with MiniMax-H3 Studio across four validated styles — **Swimwear Summer Film** ([swimwear-portraits.md](swimwear-portraits.md)), **Phone-Covering-Face Mirror Selfie** ([mirror-selfie-portraits.md](mirror-selfie-portraits.md)), **Candid 35mm Film Portraits** ([candid-film-portraits.md](candid-film-portraits.md)), and **Late-Night Front-Camera Bedtime Selfie** — supporting **Text-to-Video (`t2v`)**, **First-Frame Image-to-Video (`i2v`, recommended for peak realism)**, and **Reference-to-Video (`r2v`)**.

Use the shared production workflow for model and resolution choices. [Studio directing workflow](../directing-workflow.md)

## Standard Settings & Mode Selection

| Mode | Endpoint fields | Default `lora` | Resolution & Aspect | When to use |
| --- | --- | --- | --- | --- |
| **First-Frame (`i2v`, best quality)** | `prompt` + `image=@frame.png` | `larryvrh-v4-sparse` | `768p`, `aspect_ratio=image` | Compose & inspect an ultra-realistic first frame with `ming-image-02-design` (`9:16` or `3:4`) first, then animate it — strongest control over face, wardrobe, phone occlusion, and skin texture |
| **Text-to-Video (`t2v`)** | `prompt`, no image | `larryvrh-v4-sparse` | `768p`, `9:16` (`768×1344`) | Fast direct concept generation with no image step |
| **Reference (`r2v`)** | `prompt` + `ref_image=@char.png` (up to 6) | `pika-flex-ref2va-sparse-all` | `768p`, `9:16` (`768×1344`) | Keeping one consistent model identity across multiple scenes, angles, or outfits |

- **Duration grid**: Request `duration=10` (snaps to 243 frames = **10.125 s** at 24 fps). Always state the actual duration (`10.125-second`) in the prompt.
- **No sampler/steps overrides**: Both default LoRAs run with their fixed sampling contracts.
- **Shared visual rules**:
  - Always use **`petite, slender`**, **`slim narrow waist`**, **`delicate collarbones`**, **`slender arms`**, **`lean legs`**. **Never** use `curvy`, `voluptuous`, or `full-figured`.
  - Prefer lightweight, flattering warm-weather or intimate loungewear (bikinis, satin/lace slips, halter or off-shoulder crop tops, sheer unbuttoned shirts, cotton lace camisole pajamas); avoid bulky sweaters unless explicitly requested.
  - Always include `No readable text, subtitles, captions, logos or watermarks.` and `No internal cut.`

## First-Frame Inspection Rule (`i2v`)

When running Ming Image → H3 `i2v`:
1. Generate the first frame with `ming-image-02-design` at `9:16` (or `3:4` for `864×1184` output).
2. **Visually inspect the PNG before writing the video prompt**: pick a calm, natural resting frame (avoid frozen mid-splash hands blocking the lens or unwanted corner date stamps if you want a clean clip), verify hands/fingers, body build, and (for mirror selfies) dead-center face occlusion.
3. Adapt the shared first-frame example to the selected image. Preserve the hand holding the phone and the visible jewelry, hair, and background objects. [First-frame prompt](../h3-video-directing-guide.md#first-frame-i2v)

## 10-Second Motion & Audio Architecture

Plan the portrait as one take with three beats and sound timed to the action.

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

## Apply the shared H3 prompts

Choose the central prompt format for the Studio mode and apply the style directions above. Keep the portrait's planned framing, physical action, and sound together in the shot. The Studio API guide covers submitting a prompt file and the chosen inputs. [Text-to-video prompt](../h3-video-directing-guide.md#text-to-video-t2v) · [First-frame prompt](../h3-video-directing-guide.md#first-frame-i2v) · [Full-reference prompt](../h3-video-directing-guide.md#full-reference-r2v) · [Studio video API](../api.md#3-video-minimax-h3--fasth3)

- **Candid riverside portrait.** Frame from elbows up on the picnic blanket in warm backlight. She raises a cream instant camera, presses the shutter, then lowers it as she laughs. Time the shutter and motor whir to the press.
- **Boutique mirror selfie.** Start with the matte phone fully covering the face. Let the free hand adjust one strap while the phone hand stays fixed. End with the shutter click and a held pose.
- **Bedtime front-camera selfie.** Start on the sherpa pillow with a candlelit shelf in the upper right. She checks the screen, brushes one strand away, then settles into the pillow. Keep the slow blink, breath, and candle flicker small.
- **Shoreline reference portrait.** Use the model card for facial identity and build. Establish the clothing and beach in the description. Follow behind as she walks through foam, slows, looks back over her right shoulder, then brushes stray hair behind her ear.

## Anti-Patterns for Portrait Video

- **Drifting phone in mirror-selfie videos**: Always repeat *"Throughout the entire clip, she keeps the smartphone held squarely over the center of her face, completely covering her eyes, nose, and mouth"* — otherwise H3 may lower the phone partway through to reveal a face.
- **Big exaggerated motion in close-up selfies**: For bedtime front-camera close-ups, large head turns or wide gestures break realism immediately. Stick to micro-motions (slow blink, subtle gaze check on screen, faint sleepy smile, brushing one hair strand).
- **Overstuffed timelines**: Keep a 10 s clip to one continuous camera path and one clear gesture/reaction; avoid asking for multiple locations, outfit changes, or fast whip-pans.
