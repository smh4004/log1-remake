# Webfoot's "The Making of DBZ: The Legacy of Goku II": what it teaches

In this repo: the LoG1 remake runs on Buu's Fury's engine (Webfoot's own, after LoG2); the sprite, prop, mirroring and tile habits apply. LoG1 was made by the same studio.

Source: the 2003 promo featurette "The Making of DBZ Legacy of Goku 2" (21:11, 640x480), hosted by Christopher Sabat
(voice of Vegeta) at Webfoot Technologies. The owner sent the video on 2026-12-12. Claude watched it (150 keyframes plus a Whisper
transcript) and checked the engine facts against the LoG2 decomp (`log2-decomp/docs/rom_map.md`) and TCRF.
Timestamps are mm:ss in the video. Where something is Claude's reading and not said outright, it is marked "likely".

People (end credits): Murray Kraft (project lead, design, art), Mandi Paugh (character art), Jim Grant (art, additional design:
the animator), Andrew Meyers (art, design: concept art, world map, environment paintings), Gerry Swanson (design, art, dialogue),
Yannis Brown (music, sound effects), Paul Carmody (additional music and sound effects), Jeffrey Limm (game and tools programming),
Adam Leggett (additional tools programming), Kostandin Igor Ruiz (additional art), Pascal Pochol (director of software engineering),
Dana Dominiak (president).

## 1. Planning (00:51-02:30)
- A **short concept document** for the arcs covered (Trunks, Androids, Cell), approved first. Then **several weeks of design**:
  the gameplay elements, what makes it different, how each story element is treated.
- Days of brainstorming in a room: **rewatch the episodes the game covers** and pick what to represent. You can't cover
  everything ("the game would be 200 hours long"): pick the most important moments.
- A whiteboard of the enemies wanted and the show's areas to visit. Rewatch to stay on track and true to the series.

## 2. Character sprites: Mandi Paugh (02:50-05:15)
- **Chibi proportions on purpose:** big heads and big hair ("a tradition in Japanese RPGs"), so the characters stay
  recognisable in little space.
- **A fixed drawing box per sprite** (the pink box around Goku, 03:26): everything must fit inside it, hair included. The box
  sets the hair and head size, not the other way round.
- **Order of work:** start with the **eyes**, then decide the height and the head size, then the basic form, fill it out
  (not too symmetrical), lay in colours, then shade until it looks solid.
- **Big eyes and head** because facial expressions must read on a tiny screen.
- **Expressions by moving a few pixels:** surprised = smaller pupils and more white around them; the eye's size doesn't change
  (04:17). **Vegeta gets extra eyebrow pixels** to look angrier (04:36).
- **One sheet per character, with a personality each.** The Super Saiyan form sits on the same sheet as the base form.
- **Walks are 4 frames** (04:57-05:13): 2 or 3 would work, 4 was the best look without wasting frames. Memory decided it:
  "The Game Boy Advance can only hold so much."

## 3. Animation: Jim Grant (05:20-07:55)
- Jim takes Mandi's art (a standing pose in **front, back and side**) and makes every animation the character needs:
  run, punch, kick, jump, death.
- **Only the left side is drawn. The right side is the left mirrored** (06:05). Consequence: anything that must not swap sides
  (a scar, an eye patch, a held weapon) needs its own right-facing frames (LoG2 UE's Paragus does this with a fourth view).
- He **works zoomed in large** though the sprite is about half an inch on screen: the detail still adds up ("they won't know
  exactly why it looks really good").
- Punch from the front, the back and the side. A run **reuses the face, changed slightly**, and moves the legs each frame.
- **Props are separate art:** the Tiger Bandit's grenade (07:13-07:55) is its own sprite, added after the animation is
  done, and keyed into place on every frame (by Andrew) so it sits in the hand, never floating. The punch is the same on
  both sides, flipped.
- Seen on screen: the sheets are on a **magenta (#FF00FF) key background**, laid out per action in rows (Photoshop).

## 4. The developer menu (07:21)
- Jim opens the game on his PC (a GBA emulator window, likely VisualBoyAdvance) at a **DEBUG** screen:
  `MUSIC TEST: 0`, `SAMPLE TEST: 0`, `MAP TEST`, `ZONE: 1`, `AREA: 1`, `VARIATION 0 / 1`.
- It is still in the retail ROM: the LoG2 decomp found the same strings ("Music Test", "Sample Test", "Map Test", "Zone: %d",
  "Area: %d", "Variation: %d / %d") in code at **0x08005ABC** (`docs/rom_map.md`).
- TCRF (source: Mezmorize): Codebreaker `0202B32D:02` (US; JP `0202B371:02`) during startup, then hold Start at the title
  screen. It has the sound test (one unused track, 27) and a teleport to any level, where all six characters are available and
  upgraded.
- So the map address is **zone, area, variation**; a variation is likely the same area in another state (before or after an
  event). The game was written in C++ (asserts name `K:\Source\CharacterData.cpp`, `K:\WinGBACore\GBARam.cpp`).

## 5. Concept art: Andrew Meyers (07:59-09:25)
- Photoshop. Reference first, then a **rough sketch in light blue**, which is easy to draw a cleaner sketch over.
- Many light-blue versions until the team (and the licensor in Japan) approve one; then a **clean black-line version** for colouring.
- The final sprites end up quite different from the concept art: it's a **style guide** (the art style, how a monster
  should animate, its emotional impact), not something to copy pixel for pixel.

## 6. The world map (09:28-11:20)
- A very detailed painted overview of the world; in game it's a **perspective "kind of 3D" fly-over** of the planet.
- Built from the DBZ Encyclopedia and Japanese sketches of the world, mixed with the game's own areas so it fits both.
- **Places you can't visit are on it anyway** (Goku's house, mountains, deserts): the world feels full, and fans get
  excited to spot them.

## 7. Environment tiles: Andrew Meyers and Murray Kraft (11:30-14:40)
- Andrew paints **one large, high-resolution cliff** with every angle and lighting needed, designed to work in many combinations and
  terrains (forest, desert, snow tops).
- Murray **cuts it into pieces**: centre pieces that repeat (taller or longer cliffs), angled side pieces, corners, grass tops,
  dark and light bottoms. Seen on screen: pieces on a magenta sheet, assembled on a grid.
- **Tile-based level design:** the work goes in up front so the tiles join without looking like tiles; building levels is
  then just placing pieces creatively, which made more unique levels in less time.

## 8. Story and dialogue: Gerry Swanson (14:40-16:15)
- Original dialogue plus the show's, **edited down**: no voice acting, so all text, and page after page breaks the game's flow.
- Cut each exchange to its core, but keep each character's voice and every detail the story needs.
- Goal: **someone who never watched the show understands the story and who everyone is.**

## 9. Music and sound: Yannis Brown and Paul Carmody (16:15-19:50)
- Goal: sound like the show, not generic game music. They **wrote the show's cues down note for note** by ear.
- A 30-second TV cue had to become a **six-minute song**: the biggest challenge.
- About **100 home-made samples** (short WAVs made in Sound Forge), squeezed small. The decomp agrees: 101 sample headers
  (0x0814A8A0) and 8-bit signed PCM at 0x080E4090.
- Written in **Impulse Tracker**: note, instrument, volume, panning, vibrato, slides per row. Each track alone sounds thin;
  together they fill out.
- Why trackers: carts average about **8 MB** (LoG2 is 8 MB). A 4-minute song is over 40 MB as CD audio and about 4 MB as MP3.

## 10. What it means for each project
- **Every sprite job (PixelLab, pxl, converters):** fixed box per sprite, one size for all of a character's forms; eyes first and
  readable; expressions by moving pupils, whites and brows (small fixes, allowed by the owner's rule); 4-frame walks to match
  LoG2; side faces left and is mirrored, except asymmetric characters; props and projectiles as separate objects; zoom in to work,
  check at 1x.
- **LoG2 Ultimate Edition:** Webfoot's own developer menu (map jump by zone, area, variation; music and sample test) is in the
  code at 0x08005ABC and could serve the debug builds; Paragus's fourth view is exactly the asymmetry case above; Movie 8's dialogue
  should follow the "core plus character" rule; new movie music follows LoG2's sample-based sequences.
- **Buu's Fury Ultimate, BSO, LoG1 remake (Buu's Fury engine):** the same studio's later engine; the same rules for sprites,
  props, mirroring and dialogue. For new maps made with PixelLab (BSO's rule since 2026-12-11), make one master piece per terrain
  and cut it into a modular kit, rather than one-off whole maps.
- **LoG4 (the planned Dragon Ball Super successor):** start from a short concept document, then design weeks; pick key moments per Super arc; budget frames (4-frame walks,
  mirrored sides); tracker-style music sized for the cart; a world map that shows famous places even if they can't be visited;
  dialogue a newcomer can follow.
- **Decomps:** confirms the dev menu, the sample bank and the C++ source; zone/area/variation is the map address model.
