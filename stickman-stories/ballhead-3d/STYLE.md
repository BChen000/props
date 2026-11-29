# The 3D ball-head style: what the references do

I measured this frame by frame from 8 screen recordings GJ sent on Nov 28, 2026 (6 stories, about 7 minutes in total). The stories are a railroad that runs smooth over a canyon, a bronze jar that detects earthquakes, Japan's "career development room", a lone tree that cars keep hitting, a prisoner who tunnels into a bank vault, and a fort's rocket cart with 82 holes. The kit copies their look; the ideas are ours. `style.json` holds the same numbers for code.

## Characters
- **Proportions:** the head is about 38% of the height.
  - **Sizes in kit units:** head 0.5 m across, body about 0.45 m tall, legs about 0.4 m. The body is 0.55 to 1.0 times as wide as the head (thin clerks to big guards).
  - **Limbs:** arms and legs are about a twentieth of the head across. The hands are black balls about twice as thick as the arm. The feet are short forward stubs, or simple shoes on some characters.
- **The head:** a white oval (`#F7F6F3`), not a ball: about 10% wider than tall (552 × 502 px on GJ's crop of the railroad engineer, Nov 28). It sits a little forward on the body, so the round chin stays in front of the collar. Soft grey shading towards the edge and no shine. Its outline is a thick warm near-black, about 2.5% of the head across. It never goes dark, even in shade: the kit lets heads take only 45% of a shadow.
- **The face:** flat ink, like a sticker on the head, so it foreshortens as the head turns. Measured on GJ's crop, in head half-widths from the centre of the head; every stroke is the same ink:
  - **Eyes:** 0.27 either side of the middle. Each is a thick, slightly arched lid line (0.4 long, 0.056 thick, round ends) with a dark U-shaped pupil hanging from it (0.2 wide, 0.16 deep). The lid lines sit 0.095 above the centre.
  - **Brows:** thick mounds 0.21 above the lids: flat underneath, arched on top, 0.38 long and up to 0.08 thick, blunt at the outer end and tapering inwards.
  - **Mouth:** a small dark lens 0.23 wide, 0.365 below the centre.
  - **Default looks:**
    - the lid line with the U pupil and the lens mouth: the deadpan, knowing look, the one used most. A shorter U is a heavier lid (bored, unimpressed); tilted lids with the inner ends down are anger, inner ends up sadness; the pupils slide sideways for smug and suspicious looks.
    - big black oval dots: blank
  - **Reactions:**
    - big white-ringed eyes (0.4 across) with dot pupils: surprise, excitement and nervousness
    - closed `^ ^` arcs: joy, often with a grid of teeth
    - slanted brows joining the lids: anger
    - purple head with white steam puffs: rage
    - red glowing eyes: fury
    - a blue sweat drop at the temple: worry
    - blue tears: laughing or crying
    - spiral eyes: hypnotised
  - **Extras:** walrus or chevron mustaches, a painted beard on the lower face, aviator sunglasses with a sunset gradient, a black sunglasses bar ("cool"), round glasses, blush on kids.
- **Hair** is painted on the head, not modelled.
  - **Shape:** a brown, black or grey cap with a jagged edge and an ink border, showing mostly at the back and sides under the hat.
  - **Variants:** office workers have a side part with a white shine stripe; old men have grey sides and a bald top.
  - **3D hair:** only for an onion tuft or a bun.
- **Hats** are 3D and glossy where they would be: bowler, striped railroad cap, top hat, police cap with badge, cowboy hat, hard hat, baseball cap with a name, steel helmet, kettle hat, chef's hat, beanie, crown, headband, emperor's board crown.
- **Bodies** are beans: narrow at the top, tucked under the head, rounded and wide at the bottom.
  - **Clothes:** painted with ink details: seams, pockets, buttons, collars, lapels, ties, belts and buckles, badges, suspenders, a bandana. The trousers are a band of colour across the bottom quarter.
- **Arms and legs** are rubber hose: no elbows or knees drawn, always a little bent, and the knees bend in relaxed stances.

## Sets and light
- **Three set looks** appear in the references:
  - stylized game-engine sets (railroad, tree, rockets): saturated, sunny, soft sun shadows, bloom on lights, strong depth of field
  - cel-shaded sets with ink lines on every edge (office, prison)
  - painted 2D backdrops with 3D props (the jar)
- **What the kit makes:** the second look with the first look's lighting. Sets get thin screen-space ink lines; textured ground and walls don't.
- **Light:**
  - **Day:** a high sun from the side and front, cool blue sky fill, warm bounce from the ground. Shadows are always visible on the ground.
  - **Night:** blue, with warm lamps.
  - **Indoors:** bright and even, from overhead panels.
- **Colour:** saturated primaries; deep blue skies with white cumulus; a warm and cool contrast in every frame.

## Camera and editing
- **Pace:** a new camera set-up every 1 to 1.5 s, almost never longer than 3 s.
- **Movement:** the camera is never still: slow push-ins, dollies, orbits.
- **Shot mix:**
  - medium shots at chest height, slightly low
  - extreme close-ups for reaction beats
  - tiny characters in wide establishing shots
  - macro inserts of props, with very shallow depth of field
- **Transitions:**
  - mostly hard cuts with a small punch-in
  - sometimes a whip pan with motion blur, or a quick dissolve between places
- **The loop:** the last line runs into the first, so the Short loops.

## Captions
- **Type:** white Montserrat ExtraBold-like type with a heavy black outline (about 11 px at 1080 wide) and a soft drop shadow.
- **Words:** one to three at a time, mixed case, with the punctuation the narrator says.
- **Placement and timing:** centred at 70.5% of the height. They pop in with the words and stay until the next chunk.
- **No other text:** no title card and no other overlays. On-screen text in the world (signs, newspapers, screens) is part of the set.

## Narration and sound
- **The voice:** one male narrator, quick (195 to 200 words a minute) and dry.
- **Person:** told in the second person ("If you plant a tree...", "Imagine your boss...") or as a third-person tale.
- **Structure:**
  - **Hook:** the first sentence states a surprising claim.
  - **Escalation:** each line makes it stranger ("But it gets weirder").
  - **Payoff:** the end explains it ("So how does this keep happening? Well, it's called target fixation...").
  - **Loop:** the last sentence leads back into the first.
- **Sound:** a quiet music bed under the voice, with sound effects on key actions.

## Format
1080 x 1920 at 30 fps, 30 to 75 s.
