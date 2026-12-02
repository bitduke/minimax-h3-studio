# Phone-Covering-Face Mirror Selfie Prompting Guide

Agent reference for generating realistic, alluring East Asian female mirror-selfie portraits ("phone-covering-face" / faceless iPhone candid style) through MiniMax-H3 Studio.

## Recommended Studio Settings

- **Model**: `ming-image-02-design` (`kind=image`, `image_model=ming-image-02-design`)
- **Aspect ratio**: `3:4` (`880×1184`) for natural vertical smartphone mirror framing
- **Prompt language**: **English preferred** — explicit spatial occlusion, fabric sheen, and low-light smartphone optics (`faceless smartphone mirror selfie`, `warm tungsten bedside lamp`, `subtle low-light iPhone grain`, `satin cowl neckline`) are followed more reliably.

## Critical Rule: Ensuring the Phone Actually Covers the Face

Image models have a strong bias toward revealing a visible face. Writing only `holding a phone in front of her face` — especially combined with `tilting her head` or `angled face` — frequently causes the model to shift the phone beside her cheek.

To guarantee reliable face covering, **always include explicit occlusion language**:

- Lead with `Candid faceless smartphone mirror selfie`
- Specify exact placement: `holds a [color/material] smartphone squarely over the center of her face, completely covering her eyes, nose, and mouth so her entire face is hidden behind the phone`
- Keep her head facing the mirror (pose the **hips/shoulders** at an angle for curves, not a side-profile head turn)

> Only use partial-occlusion phrasing (`covering half her face, leaving one eye and soft side profile visible`) when the user specifically wants a half-peek look.

## Core Aesthetic DNA

What makes these images read as authentic, alluring iPhone snapshots rather than synthetic AI glamour:

1. **Intimate medium framing (`head to hips` or `head to mid-thigh`)**: Closer mirror distance yields dramatically better hand/phone realism, skin texture, and intimate presence than distant full-body shots.
2. **Expressive hair, neck, and shoulders**: Because the face is hidden, visual allure comes from the neck, collarbone, bare shoulders, and hair — messy tortoiseshell/pearl claw-clip updos with wispy neck tendrils, damp post-shower tousled hair, or voluminous dark waves cascading over one bare shoulder.
3. **Private lived-in spaces + warm directional lighting**: Warm overhead fitting-room spotlights with linen curtains, steamy minimalist bathroom vanity sconces, dim hotel/bedroom amber bedside lamps, or sunset rays through sheer curtains.
4. **Alluring wardrobe with realistic fabric physics**: Prioritize textiles that catch ambient light naturally — silk satin, delicate French lace trim, fine ribbed off-shoulder knits, sheer cropped cardigans, slipped robes, sheer black stockings, and thin-strap corset silhouettes.
5. **Natural S-curve posture**: Subtle hip tilt, one hand resting lightly on the waist, thigh, or marble sink edge, relaxed fingers holding the phone — never rigid straight-on mannequin poses.
6. **Unretouched smartphone optics**: Authentic skin sheen on collarbones and shoulders, realistic mirror glass reflections or light bathroom steam, and gentle low-light iPhone grain.

## 6-Slot Prompt Formula

Assemble each prompt as natural descriptive prose across six slots:

1. **Shot Type & Framing**: `Candid faceless smartphone mirror selfie in a [private setting], medium shot from head to [hips / mid-thigh]`.
2. **Subject & Hair**: Petite, slender young East Asian woman in her early 20s with a slim narrow waist and delicate shoulders + tactile hair detail (`dark hair loosely clipped up in a tortoiseshell claw clip with wispy tendrils framing her neck`, `damp tousled dark hair after a shower`, `voluminous dark waves spilling over one bare shoulder`).
3. **Explicit Phone Occlusion**: `holds a [matte black / matte white / clear-case / tortoiseshell-case] smartphone squarely over the center of her face, completely covering her eyes, nose, and mouth so her entire face is hidden behind the phone`.
4. **Alluring Wardrobe & Posture**: Form-fitting or delicately draped outfit (satin slip, lace cami + slipped cardigan/robe, off-shoulder knit + sheer stockings, slipped oversized post-shower top, corset mini dress) + feminine stance (`subtle S-curve hip tilt`, `one hand resting lightly on her waist`, `leaning gently against the marble sink`, `kneeling gracefully on a bedroom rug`).
5. **Private Environment & Props**: Grounded clutter/details that sell authenticity — beige linen fitting-room curtains and wooden hangers, marble bathroom sink with skincare bottles and light steam haze, warm bedside lamp and unmade hotel linens, perfume bottles on a marble vanity, sheer sunlit bedroom curtains.
6. **Lighting & Smartphone Finish**: `warm overhead spotlights`, `dim warm amber bedside lamp light`, `golden-hour sunbeams through sheer curtains`, plus `authentic low-light iPhone snapshot grain`, `unretouched natural skin texture`, `soft sheen on collarbone and satin`.

## High-Yield Vocabulary Bank

| Dimension | Useful Phrases |
|---|---|
| Face Occlusion | `candid faceless smartphone mirror selfie`, `smartphone held squarely over the center of her face`, `completely covering her eyes, nose, and mouth`, `entire face hidden behind the phone` |
| Framing / Pose | `medium shot from head to mid-thigh`, `medium close-up from head to hips`, `subtle S-curve hip tilt`, `one hand resting lightly on her waist`, `leaning gently against the marble sink`, `kneeling on a soft bedroom rug` |
| Body / Build | `petite, slender build`, `slim narrow waist`, `delicate collarbones and slender arms`, `lean toned thighs`, `lithe feminine silhouette` |
| Hair / Neck | `dark hair clipped loosely in a tortoiseshell claw clip`, `wispy tendrils framing her neck`, `damp tousled post-shower hair`, `voluminous dark waves spilling over one bare shoulder`, `dainty silver collarbone necklace`, `thin silver choker` |
| Wardrobe (Intimate / Pure-Desire) | `oversized heather-grey cotton top slipped wide off one bare shoulder revealing a delicate black lace strap`, `ivory silk lace-trimmed camisole with a soft cardigan slipped off both shoulders`, `sheer cropped ribbed cardigan fastened at just one button over a black lace cami`, `cream floral corset-style mini dress with thin straps` |
| Wardrobe (Sultry / Glam) | `figure-hugging deep wine-red silk satin slip dress with cowl neckline and lace hem`, `form-fitting black off-shoulder ribbed mini dress with sheer black stockings`, `champagne silk lace-trim camisole and matching satin shorts with a sheer silky robe slipped around her elbows`, `black satin and sheer floral-lace slip nightdress`, `pearl-white draped cowl-neck silk halter top with fitted black mini skirt` |
| Spaces & Light | `boutique fitting room with beige linen curtains and warm overhead spotlights`, `minimalist bathroom vanity with warm sconce light and light steam haze`, `dimly lit bedroom with warm amber bedside lamp`, `boutique hotel mirror with warm lamps and night city skyline outside`, `golden-hour sunlight streaming through sheer curtains` |
| Optics / Realism | `authentic unedited iPhone photo texture`, `subtle low-light smartphone grain`, `realistic skin sheen on collarbones`, `faint mirror glass reflection`, `natural unretouched skin tones` |

## Anti-Patterns (Avoid)

- **Never use `curvy`, `voluptuous`, or `full-figured`**: In image-model training distributions, `curvy` strongly triggers heavy waists, wide hips, and thick thighs rather than a slim East Asian hourglass silhouette. Always use **`petite, slender`**, **`slim narrow waist`**, **`delicate collarbones and slender arms`**, and **`lean silhouette`**, letting the outfit cut and subtle hip tilt create natural feminine lines.
- **Weak occlusion cues**: Avoid `holding phone near face` or `tilting her face sideways` if strict face-covering is required; the model will expose the face.
- **Overly distant full-body mirrors**: Wide full-length shots shrink the phone and hands, increasing finger artifacts and losing intimate atmosphere. Keep most shots medium (`head to hips / mid-thigh`).
- **Overly modest / stiff everyday styling** (when alluring mood is requested): Heavy blazers, boxy trousers, or rigid straight stances dilute femininity. Use neckline/shoulder exposure, waist definition, soft drape, and warm lighting instead.
- **Artificial studio polish**: Avoid `studio beauty lighting`, `airbrushed flawless skin`, `8K HDR`, or `fashion magazine cover` — they destroy the authentic personal mirror-selfie illusion.

## Multi-Shot Set Tips

- For a 10-image batch, balance **2–3 intimate everyday "pure-desire" scenes** (post-shower bathroom vanity, sunlit fitting room) with **7–8 sultry warm-light scenes** (dim bedroom satin slips, hotel off-shoulder + sheer stockings, sunset silk robe, warm vanity halter) so the set feels varied yet cohesive.
- Vary **mirror type and background cues** (fitting room curtains, misty bathroom vanity, arched bedroom mirror, hotel wall mirror, leaning floor mirror with rug) and **phone case color** (matte black, matte white, clear, tortoiseshell, pastel) so consecutive shots do not look duplicated.

## Proven Reference Prompts

**Fitting room (tortoiseshell claw clip + black lace satin slip)**:
> Candid faceless smartphone mirror selfie inside a warm boutique fitting room, medium shot from head to mid-thigh. A petite, slender young East Asian woman in her early 20s with a slim narrow waist, delicate collarbones, and dark hair loosely clipped up in a tortoiseshell claw clip with wispy strands framing her neck holds a matte black smartphone squarely over the center of her face, completely covering her eyes, nose, and mouth so her entire face is hidden behind the phone. She wears a figure-hugging black satin slip dress with delicate sheer lace trim along the sweetheart neckline, thin spaghetti straps, and a dainty silver collarbone necklace, posing with a subtle feminine hip tilt. Warm overhead fitting-room spotlights, beige linen curtains and hanging clothes behind her, authentic unedited iPhone photo texture, natural skin sheen.

**Dim bedroom (voluminous waves + wine-red satin cowl slip)**:
> Candid faceless smartphone mirror selfie in a dimly lit bedroom at night with warm golden bedside lamp glow, medium shot from head to upper thigh. A petite, slender young East Asian woman in her early 20s with a slim narrow waist, delicate slender arms, and voluminous dark waves cascading over one bare shoulder stands facing a tall mirror with a subtle S-curve hip tilt and one hand lightly touching her waist. Her entire face is completely blocked by a sleek dark smartphone held squarely over the middle of her face, hiding her eyes, nose, and mouth. She wears a form-fitting deep wine-red silk satin mini slip dress with a draped cowl neckline and lace hem catching soft warm reflections, authentic low-light iPhone grain, natural unretouched skin.

**Post-shower bathroom (damp tousled hair + slipped off-shoulder grey top)**:
> Candid faceless night smartphone mirror selfie at a minimalist hotel bathroom vanity under soft warm overhead light, medium shot from head to hips. A young East Asian woman in her early 20s with wet tousled dark hair clipped messily at the back wears an oversized thin heather-grey cotton top slipped wide off one bare shoulder revealing her collarbone and a delicate black lace bra strap beneath. She leans slightly forward with one hand resting on the marble sink and holds a silver smartphone squarely in the center of her face, completely blocking her entire face behind the phone. Subtle warm shadows, misty glass reflection, authentic unedited iPhone photo.
