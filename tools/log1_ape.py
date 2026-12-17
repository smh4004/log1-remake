"""Great Ape Gohan, Turles's film: a boss-class actor whose frames are PixelLab art, src/art/great_ape_gohan.png (made by tools/ape_sheet.py).

The owner, Dec 16 2026: "great ape Gohan sprite is shit"; the sprite itself, its animation and its size or placement were all wrong (LoG1's
32x64 oozaru, drawn by src/flight.c's big figure, showed only its bottom half). "If we can mcp the ape go for it ... but it should fit the art
style exactly"; then "just base fur only and 64x64 is good". So: a fur-only Great Ape, black outline, light from the top left, standing
about 53 px tall in a 64x64 cell, against Goku's 32.

Frames are 64x64 cells, one OBJ piece each (Buu's Fury gives class 0x10 actors 4 KB of OBJ VRAM a frame), like Cooler's final form. His feet
are on one row in every direction (the sheet's "feet", 57): his walk's forward foot and a hit's stumble reach 5 rows lower, and nothing may
touch the cell's edge. That row is passed on to log1_actors.big_frame, which places it 7 rows below the actor's spot, on his shadow, as LoG's
own boss frames have their feet (on row 63 of theirs). His side view faces left with its middle on column
32, as the engine mirrors it about the cell's middle to face right. His colours are his own ramps (fur, tan, red), each mapped to the nearest
distinct entries of Buu's Fury's sprite palette, so no palette entry changes.
"""
import json, os
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = os.path.join(ROOT, 'src', 'art', 'great_ape_gohan.png')
SLOTS = {0: 'idle', 1: 'walk', 4: 'punch', 9: 'hurt', 18: 'punch'}       # Buu's Fury enemy slot -> his animation
COUNTS = {0: 2, 1: 4, 4: 4, 9: 3, 18: 4}                                # frames the enemy template's slots play
DIRS = ('down', 'up', 'side')
BF = {(5, 2, 2): 1,                                                     # outline: black
      (21, 4, 4): 62, (59, 31, 29): 77, (90, 52, 34): 208, (127, 84, 55): 207,     # fur, dark to light (207, not the nearer 204: that one is grey)
      (159, 104, 43): 206, (182, 119, 60): 81, (214, 166, 89): 201, (251, 235, 213): 68,   # tan face, chest, hands and feet; teeth
      (97, 6, 5): 31, (156, 19, 15): 32}                                # eyes and mouth


def sheet():
    """{(animation, direction): [64x64 arrays of his palette's indices]}, his palette (16 RGB rows, 0 unused)."""
    im = Image.open(SHEET); a = np.array(im); pal = np.array(im.getpalette()[:48]).reshape(16, 3)
    lay = json.load(open(SHEET[:-4] + '.json')); C = lay['cell']; rows = {}
    for i, r in enumerate(lay['rows']): rows[r['anim'], r['dir']] = [a[i * C:(i + 1) * C, j * C:(j + 1) * C] for j in range(r['frames'])]
    return rows, pal, lay


def lut(pal):
    """His palette's index -> Buu's Fury OBJ palette entry."""
    m = np.zeros(256, np.uint8)
    for i in range(1, 16):
        c = tuple(int(v) for v in pal[i])
        if c in BF: m[i] = BF[c]
    return m


def frames(l2, bf):
    """{Buu's Fury slot: [down frames, up frames, side frames]} of 64x64 cells in Buu's Fury's colours, and 'feet': their feet's row
    (log1_actors.Actors.boss makes the actor)."""
    rows, pal, lay = sheet(); m = lut(pal)
    out = {slot: [[m[c] for c in rows[anim, d]] for d in DIRS] for slot, anim in SLOTS.items()}
    out['feet'] = lay['rows'][0]['feet']                                 # his feet's row: drawn where everyone's are, on his shadow
    return out


def check(bf):
    """Fails (returns the broken rules) when: a colour he uses has no palette entry, or two share one, or an entry strays far from his colour;
    a slot has the wrong number of frames; a frame is empty or touches the cell's edge; his standing feet aren't on the sheet's one feet row in every
    direction, or a walking frame's are more than a row above it (his step's own bob); his standing and first walking frames don't line up (top of the head, within 2 rows);
    or his standing side view's middle isn't the cell's middle (the engine mirrors it about that)."""
    import mapkit
    from room_test import lab
    bad = []; rows, pal, lay = sheet(); m = lut(pal); P = mapkit.palette(bf)[256:]
    feet = {r['feet'] for r in lay['rows']}
    if len(feet) != 1: bad.append('directions stand on different rows %s' % sorted(feet))
    FEET = min(feet)
    used = sorted({int(i) for fs in rows.values() for f in fs for i in np.unique(f) if i})
    for i in used:
        c = tuple(int(v) for v in pal[i])
        if not m[i]: bad.append('colour %s has no palette entry' % (c,)); continue
        d = float(np.sqrt(((lab(np.array([c], np.uint8))[0] - lab(np.array([P[m[i]]], np.uint8))[0]) ** 2).sum()))
        if d > 20: bad.append('colour %s -> entry %d %s is %.0f away' % (c, m[i], tuple(int(v) for v in P[m[i]]), d))
    if len({int(m[i]) for i in used}) != len(used): bad.append('two of his colours share a palette entry')
    for slot, anim in SLOTS.items():
        for d in DIRS:
            if len(rows[anim, d]) != COUNTS[slot]: bad.append('slot %d %s: %d frames, the slot plays %d' % (slot, d, len(rows[anim, d]), COUNTS[slot]))
    for anim in sorted(set(SLOTS.values())):
        for d in DIRS:
            for k, f in enumerate(rows[anim, d]):
                if not f.any(): bad.append('%s %s frame %d is empty' % (anim, d, k)); continue
                if f[0].any() or f[-1].any() or f[:, 0].any() or f[:, -1].any(): bad.append('%s %s frame %d touches the cell edge' % (anim, d, k))
    for d in DIRS:
        st, wk = rows['idle', d], rows['walk', d]
        for k, f in enumerate(st):
            if np.nonzero(f)[0].max() != FEET: bad.append('standing %s frame %d: feet on row %d, not %d' % (d, k, np.nonzero(f)[0].max(), FEET))
        for k, f in enumerate(wk):
            if np.nonzero(f)[0].max() < FEET - 1: bad.append('walking %s frame %d: feet on row %d, above %d' % (d, k, np.nonzero(f)[0].max(), FEET))
        if abs(int(np.nonzero(st[0])[0].min()) - int(np.nonzero(wk[0])[0].min())) > 2: bad.append('%s: standing and walking frames out of line' % d)
    ys, xs = np.nonzero(rows['idle', 'side'][0]); mid = np.median(xs[ys >= FEET - 9])
    if abs(mid - 32) > 1: bad.append('standing side view: his middle at column %.1f, not 32' % mid)
    return bad


if __name__ == '__main__':
    import sys
    sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'vendor', 'gero-tools', 'tools')]
    bad = check(open(os.path.join(ROOT, 'rom', 'bf.gba'), 'rb').read())
    print('\n'.join(bad) or 'Great Ape Gohan: all rules hold'); sys.exit(1 if bad else 0)
