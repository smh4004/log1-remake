# LoG1 Remake: noted for later

Things the owner has decided on but asked to leave for now. Newest first.

## Giant Lord Slug: redo with PixelLab (noted 2026-12-16)

The owner, Dec 16 2026: "we have to use pixellab for slug no other options", then "For now just note it don't make him we'll do it later".
Not started; nothing about him has changed.

- **Now:** Lord Slug's giant form (look `slug2`, Turles's film's successor in `tools/log1_movies.py`) is Piccolo's frames in Slug's colours
  at twice the size, drawn by `src/flight.c`'s big figure. It draws whole (checked in the emulator, Dec 16), but it reads as a dark,
  blocky blob.
- **Where new art goes:** a 64x64 boss-class actor, as Cooler's final form (`tools/log1_cooler.py`) and Great Ape Gohan
  (`tools/log1_ape.py`) are: a frame maker registered in `tools/log1_actors.py` `BOSSES`, the phase's `big=...` replaced by `tall=True`.
  `log1_actors.big_frame` takes a `feet` row, so frames can keep room below the feet for a forward step.
- **Lessons from Great Ape Gohan (Dec 16):** a PixelLab redraw with PixelLab's template animations (breathing-idle, walking-8-frames,
  cross-punch, taking-punch) was turned down: "doesn't fit art style doesn't look right moving in any frames and choppy and bad". The
  template clips redraw every frame (details shift from frame to frame), and their shading is softer and more detailed than LoG's.
  Before spending on Slug, agree the look and the motion with the owner on a single direction first. The prompt block in
  `docs/art_prompts.md` (S2) has the measured style spec.
