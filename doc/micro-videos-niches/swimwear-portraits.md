# Swimwear Portraits (泳装写真)

A portrait Micro Videos niche for candid summer swimwear photography with fictional young adult subjects. Each 10–15 second clip uses a single observable action in an outdoor pool or coastal setting. Use a light Japanese summer photobook look with natural skin texture, soft analog halation, fine film grain, and spontaneous expressions. Light faces with open shade or diffused daylight. Keep facial highlights soft and skin texture visible. Reserve strong glints for water, sparse droplets, and wet hair. Vary framing, swimwear, props, and time of day across the batch. [Swimwear photography guide](../ai-portraits/swimwear-portraits.md)

## First frames and approval

Use Ming Image 0.2 Design in portrait `9:16` to compose the opening images. Leave room for the intended hand gesture, movement, or prop and check them at the planned delivery framing. Save each image as `first-frame.png` inside its numbered video directory. At the image review stage, show the numbered candidates and wait for the user to approve the corresponding frames.

## Video and delivery

Animate each approved frame with first-frame `i2v`, 768p, and `larryvrh-v4-sparse`. A single take begins with visible movement or anticipation, develops one small physical action, then holds the reaction or result. Use location sound such as water, wind, and footsteps. Dialogue and music are optional only when called for in the brief. [Portrait video direction](../ai-portraits/video-portraits.md#10-second-motion--audio-architecture) · [First-frame prompt format](../h3-video-directing-guide.md#first-frame-i2v)

Continue in the same project directory and assign each new work the next unused number. Keep `first-frame.png`, `prompt.md`, the accepted `source.mp4`, `video.2x.mp4`, and the checked transcription in the same numbered directory. Record the actual runtime, job IDs, and any available transcription exports. [Micro Videos workflow](../micro-videos-workflow.md)
