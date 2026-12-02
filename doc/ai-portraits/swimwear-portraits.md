# Swimwear Portrait Prompting Guide (Candid 35mm Summer Film)

Agent reference for generating cohesive, natural, candid summer swimwear portraits (Japanese 35mm film / boyfriend-POV vacation diary aesthetic) through MiniMax-H3 Studio.

## Recommended Studio Settings

- **Model**: `ming-image-02-design` (`kind=image`, `image_model=ming-image-02-design`)
- **Aspect ratio**: `3:4` (`880×1184`) for vertical photo-book / social portrait framing
- **Prompt language**: **English preferred** — optical and analog film terminology (`35mm Kodak Portra 400`, `golden hour rim light`, `soft halation`, `shallow depth of field`, `candid boyfriend POV`) produces more consistent film texture and lighting than literal translations. Chinese is also supported natively by Ling-mini-2.0 when requested.

## Core Aesthetic DNA

The appeal of this style comes from **eliminating studio polish and posed glamour** in favor of an unscripted, sunlit vacation snapshot captured by a companion:

1. **Intimate, unposed perspective**: Boyfriend-POV interaction, mid-laugh moments, candid glances over the shoulder, or quiet resting moments.
2. **Real skin and wet hair**: Visible natural skin texture, sun-flushed cheeks, water droplets glistening on shoulders/collarbone, and damp wispy strands or messy buns — never airbrushed plastic skin.
3. **Restrained wardrobe**: Low-saturation solids (cream white, classic black, dusty blue, burgundy, olive green) or small vintage prints (micro-gingham, tiny cherry/floral), often softened with a sheer white linen shirt or lightweight knit cardigan slipped off the shoulders.
4. **Natural sunlight + analog optics**: Dappled afternoon shade or warm golden-hour backlight, glowing hair rim light, soft halation on water speculars, faint lens flare, muted low-contrast shadows, and subtle 35mm film grain.
5. **Imperfect foreground depth**: Out-of-focus foreground elements (splashing water, a hand shielding the lens, a toy water gun, a chilled glass bottle, a POV hand holding hers, or a blurred finger near the frame edge) sell immediacy and depth.

## 6-Slot Prompt Formula

Build every prompt by combining these six layers in natural descriptive prose (no keyword spam):

1. **Medium & POV**: `Candid 35mm film photograph, boyfriend POV summer vacation snapshot` + camera angle (`slightly high angle`, `close-up`, `over-the-shoulder`).
2. **Subject, Hair & Expression**: Young East Asian woman in her early 20s, wet dark wispy bangs / loose messy damp bun, minimal natural makeup, authentic unretouched skin with water droplets, natural candid expression (eyes-closed laugh, relaxed upward gaze, serene eyes-closed tilt under water, quiet downward smile).
3. **Swimwear & Layering**: Simple silhouette + muted color or micro-print; optionally add one loose cover-up (`sheer white linen shirt draped off her shoulders`, `cream knit cardigan slipped around her elbows`) for non-water shots.
4. **Action & Foreground Element**: Give her something to interact with (`reaching one hand toward the lens to block splashing water`, `aiming a translucent colorful toy water gun at the camera`, `resting her chin on folded forearms on the stone pool edge with an out-of-focus beer bottle in the right foreground`, `an out-of-focus foreground hand holding hers`).
5. **Environment**: Choose grounded tropical resort or coastal locations — resort pool with palms and umbrellas, outdoor stone-wall tropical shower, golden-hour shallow surf, shaded wooden beach cabana, weathered wooden pier with a canvas tote bag, sunlit rocky shoreline.
6. **Lighting & Film Finish**: Specify exact sun quality (`dappled afternoon sunlight`, `strong afternoon backlight turning spray into golden sparkles`, `warm golden-hour rim light`), optical cues (`shallow depth of field`, `soft halation`, `faint lens flare`), and film look (`Kodak Portra 400 grain`, `low-contrast Fujifilm negative palette`). Optionally add a retro orange-red date stamp (`"'25 7 18"`) to **1–2 shots out of 10** — never every image.

## High-Yield Vocabulary Bank

| Dimension | Useful Phrases |
|---|---|
| Camera / Film | `candid 35mm film photograph`, `Kodak Portra 400`, `Fujifilm negative aesthetic`, `35mm lens`, `fine analog grain`, `soft halation`, `subtle lens flare`, `shallow depth of field` |
| POV / Framing | `boyfriend POV snapshot`, `slightly high-angle close-up`, `over-the-shoulder glance`, `foreground hand softly out of focus`, `blurred edge framing`, `spontaneous handheld feel` |
| Hair / Skin | `wet wispy bangs clinging to forehead`, `loose messy damp bun`, `stray wet strands framing neck`, `authentic unretouched skin texture`, `sun-flushed cheeks`, `glistening water droplets on collarbone` |
| Lighting | `golden hour backlight`, `glowing rim light on hair and shoulders`, `dappled sunlight through palm leaves`, `liquid gold ocean reflections`, `cool shade with bright backlit sea behind` |
| Wardrobe | `creamy white string bikini`, `minimalist black tie-side bikini`, `dusty-blue halter swimsuit`, `textured burgundy bikini`, `olive-green cutout one-piece`, `red-and-white micro-gingham bikini`, `white cherry-print bikini`, `sheer white linen cover-up shirt` |
| Props / Foreground | `flying water droplets`, `colorful translucent toy water gun`, `chilled glass bottle with lime slice`, `casual canvas tote bag`, `draped pastel pool towel`, `retro orange-red film date stamp "'25 7 18"` |

## Anti-Patterns (Avoid)

- **Avoid `curvy` / `voluptuous`**: These tokens strongly bias toward thick waists and heavy thighs. For a slim, delicate East Asian beach figure, prefer `petite, slender`, `slim narrow waist`, `delicate collarbones`, and `lean proportions`.
- **Commercial / studio triggers**: `studio lighting`, `glamour photography`, `fashion editorial`, `runway pose`, `beauty dish`, `flawless porcelain skin`, `heavy makeup` — these immediately kill the candid diary feel.
- **Digital over-processing triggers**: `8K ultra sharp`, `HDR`, `hyper-detailed`, `cinematic teal and orange`, `vivid neon colors` — these produce harsh digital contrast instead of soft analog light.
- **Monotonous sets**: When generating a multi-shot series (e.g., 10 images), vary **shot distance** (tight close-up vs. medium vs. back-turn), **time of day** (bright afternoon pool vs. golden-hour beach), **wet/dry state** (in-water splash, outdoor shower, shaded cabana, pier), and **swimwear color/cut**.

## Multi-Shot Set Workflows

### 1. Style Exploration / Diverse Series (`t2i`)

Submit 6–10 independent `kind=image` jobs with `image_model=ming-image-02-design` and `aspect_ratio=3:4`, varying scene, lighting, foreground prop, and swimwear across each prompt while keeping the 35mm candid film cues constant.

### 2. Same-Subject Vacation Diary / 9-Grid (`i2i`)

1. Generate candidate portraits via `t2i` and pick the best reference image with clear facial features and authentic skin texture.
2. Switch to edit mode (`kind=image`, `image_model=ming-image-02-design`, `aspect_ratio=image`, `ref_image=<chosen_portrait>`).
3. Explicitly state what to preserve (`Preserve the exact face, hairstyle, and slender build of the young East Asian woman from the reference image`) before describing the new swimwear, pose, foreground interaction, location, and natural lighting.

## Reference Prompt Examples

**Pool splash (bright afternoon + foreground hand + date stamp)**:
> Candid 35mm film photograph, boyfriend POV summer vacation snapshot. A young East Asian woman in her early 20s in a resort swimming pool wearing a creamy white string bikini, laughing with her eyes squinted shut as she playfully reaches one hand toward the lens to block splashing water. Foreground hand and flying water droplets softly out of focus, wet dark wispy hair clinging to her sun-flushed cheeks and collarbone, authentic natural skin texture glistening with water, dappled afternoon sunlight through tropical leaves, soft halation, subtle Kodak Portra 400 grain, retro orange-red film date stamp "'25 7 18" in the bottom-left corner, shallow depth of field.

**Golden-hour pier (warm backlight + layering + calm mood)**:
> Candid 35mm film portrait at sunset on a weathered wooden pier extending over the sea. A young East Asian woman wearing a deep-V black one-piece swimsuit sits hugging her knees on the wooden planks, a lightweight cream knit cardigan slipped down around her elbows. Sea breeze blowing damp dark hair across her cheek as she gazes pensively off to the side, a casual canvas tote bag beside her, vast ocean shimmering with liquid gold sunset reflections behind her, warm nostalgic halation, subtle orange-red film date stamp "'25 7 20" in the lower right.
