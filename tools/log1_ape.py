"""Great Ape Gohan, Turles's film: LoG1's own fur-only Great Ape (sprite oozaru1; oozaru2 is Vegeta's, in armour) as a boss-class actor,
read from rom/log1.gba at build time. Nothing here holds art.

The owner, Dec 16 2026: "great ape Gohan sprite is shit"; the sprite, its animation and its size or placement were all wrong. LoG1's
32x64 figure went through src/flight.c's big-figure path, which drew only its bottom half. A PixelLab redraw followed ("just base fur
only and 64x64 is good") and was turned down: "doesn't fit art style doesn't look right moving in any frames and choppy and bad". So it
is LoG1's own art again, drawn whole: each 32x64 frame in the middle of a 64x64 cell, one OBJ piece (Buu's Fury gives class 0x10 actors
4 KB of OBJ VRAM a frame, as for Cooler's final form), feet and LoG1's own drop shadow on the cell's bottom rows, where every LoG frame
has them (7 below the actor's spot).

LoG1 drew him with three poses in each direction (down, up, side facing left): row 0 standing, row 1 mid-step, row 5 arms up roaring.
Buu's Fury's slots play them as LoG1 played them: a two-pose walk, the roar for his attacks.
"""
import os
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITE = 76                                                             # oozaru1 in LoG1's SPRITES.txt (log1-decomp's assets/areas)
POSES = (0, 1, 5)                                                       # the rows LoG1 has frames in: standing, mid-step, roaring
SLOTS = {0: [0, 0], 1: [0, 1, 0, 1], 4: [0, 5, 5, 0], 9: [1, 0, 0], 18: [0, 5, 5, 0]}   # Buu's Fury slot -> LoG1 rows, the slot's frame count
DIRS = (0, 1, 2)                                                        # LoG1's columns: down, up, side (facing left)


def cell(log1, rec, row, col, cmap):
    """LoG1's 32x64 frame (its origin 8 px in from the left and 56 down, as all of his frames have it) in the middle of a 64x64 cell."""
    import struct, log1_sprites as S
    p = S.u32(log1, (S.u32(log1, rec + 0x28) & S.MASK) + 4 * (row * 4 + col)) & S.MASK
    x, y, w, h = struct.unpack_from('<hhHH', log1, p); gfx = S.u32(log1, p + 12) & S.MASK
    assert (x, y, w, h) == (-8, -56, 32, 64), (row, col, x, y, w, h)
    raw = np.frombuffer(log1, np.uint8, w * h // 2, gfx); px = np.empty(w * h, np.uint8); px[0::2] = raw & 15; px[1::2] = raw >> 4
    im = np.zeros((h, w), np.uint8)
    for k in range(w * h // 64): im[(k // 4) * 8:(k // 4) * 8 + 8, (k % 4) * 8:(k % 4) * 8 + 8] = px[k * 64:k * 64 + 64].reshape(8, 8)
    out = np.zeros((64, 64), np.uint8); out[:, 16:48] = cmap[im]
    return out


def frames(l2, bf):
    """{Buu's Fury slot: [down frames, up frames, side frames]} of 64x64 cells in Buu's Fury's colours (log1_actors.Actors.boss makes the actor)."""
    import log1_sprites as S
    log1 = open(os.path.join(ROOT, 'rom', 'log1.gba'), 'rb').read(); rec = S.record(log1, log1[S.SETS + SPRITE]); cmap = S.colour_map(log1, rec, bf)
    poses = {(r, c): cell(log1, rec, r, c, cmap) for r in POSES for c in DIRS}
    return {slot: [[poses[r, c] for r in rows] for c in DIRS] for slot, rows in SLOTS.items()}


def check(bf, names):
    """Fails (returns the broken rules) when: sprite SPRITE isn't LoG1's oozaru1; a slot's frame count isn't the enemy template's
    (standing 2, walk 4, attack 4, hit 3); a frame is empty or touches the cell's sides or top; his lowest row isn't the cell's bottom row
    in every pose (feet and shadow where every LoG frame has them); or a standing frame's middle isn't the cell's middle (the engine mirrors
    the side view about it)."""
    bad = []
    if names[SPRITE] != 'oozaru1': bad.append('sprite %d is %s, not oozaru1' % (SPRITE, names[SPRITE]))
    fr = frames(None, bf); counts = {0: 2, 1: 4, 4: 4, 9: 3, 18: 4}
    for slot, dirs in fr.items():
        for d, ims in enumerate(dirs):
            if len(ims) != counts[slot]: bad.append('slot %d dir %d: %d frames, not %d' % (slot, d, len(ims), counts[slot]))
            for k, im in enumerate(ims):
                ys, xs = np.nonzero(im)
                if not len(ys): bad.append('slot %d dir %d frame %d is empty' % (slot, d, k)); continue
                if ys.min() == 0 or xs.min() == 0 or xs.max() == 63: bad.append('slot %d dir %d frame %d touches the cell edge' % (slot, d, k))
                if ys.max() != 63: bad.append('slot %d dir %d frame %d: lowest row %d, not 63' % (slot, d, k, ys.max()))
    for d in DIRS:
        ys, xs = np.nonzero(fr[0][d][0])
        if abs((xs.min() + xs.max()) / 2 - 31.5) > 4: bad.append('standing dir %d: his middle at column %.1f, not the cell\'s' % (d, (xs.min() + xs.max()) / 2))
    return bad


if __name__ == '__main__':
    import sys
    sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'vendor', 'gero-tools', 'tools')]
    names = [l.split()[1] for l in open(os.path.join(ROOT, 'out', 'converted', 'log1data', 'assets', 'areas', 'SPRITES.txt'))]
    bad = check(open(os.path.join(ROOT, 'rom', 'bf.gba'), 'rb').read(), names)
    print('\n'.join(bad) or 'Great Ape Gohan: all rules hold'); sys.exit(1 if bad else 0)
